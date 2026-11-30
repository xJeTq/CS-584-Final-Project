"""Audit B1-B5 local deliverables without fitting or running test inference again."""
from __future__ import annotations

import json
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import joblib
import numpy as np
import pandas as pd

from src.experiment_io import (LOCK, LEDGER, SOURCE_SNAPSHOT, check_locked_inputs,
                               read_json, sha256, verify_input_hashes)
from src.eval import evaluate_binary
from src.validate_current_data import validate


def check_predictions(lock, ledger, manifest):
    """Recompute metrics from saved predictions; never call model inference."""
    baseline = pd.read_csv('results/B_baselines.csv', keep_default_na=False).set_index('model')
    assert set(baseline.index) == {'token', 'char'}
    assert baseline.partition.eq('test').all() and baseline.n_samples.eq(lock['test_rows']).all()
    test_ids = set(manifest.index[manifest['split'].eq('test')])
    predictions, metrics = {}, {}
    for name, item in lock['models'].items():
        record = ledger['models'][name]
        assert record['status'] == 'complete' and record['metric_evaluations'] == 1
        path = Path(f'results/B_final_test/B_test_{name}_predictions.csv')
        assert sha256(path) == record['predictions_sha256']
        data = pd.read_csv(path)
        assert data.id.is_unique and set(data.id) == test_ids
        assert data.label.tolist() == manifest.loc[data.id, 'label'].tolist()
        assert data.source_dataset.tolist() == manifest.loc[data.id, 'source_dataset'].tolist()
        assert data.prediction.eq(data.probability_malicious.ge(lock['threshold']).astype(int)).all()
        computed = evaluate_binary(data.label, data.prediction, data.probability_malicious)
        saved = json.loads(Path(f'results/B_final_test/B_test_{name}_metrics.json').read_text())
        for key, value in computed.items():
            if isinstance(value, (float, int)):
                assert np.isclose(value, saved[key], atol=1e-12, rtol=0), (name, key)
                if name in baseline.index:
                    assert np.isclose(value, baseline.loc[name, key], atol=1e-12, rtol=0), (name, key)
            else:
                assert value == saved[key]
        predictions[name], metrics[name] = data, computed
    return predictions, metrics


def check_cv(lock, manifest):
    """Verify the complete grid, training-only folds and pre-test selection."""
    sensitivity = pd.read_csv('results/B_sensitivity.csv', keep_default_na=False)
    actual = set(zip(sensitivity.feature_kind, sensitivity.C,
                     sensitivity.penalty, sensitivity.class_weight))
    expected = {(kind, C, penalty, weight) for kind in ['token', 'char']
                for C in [.1, 1., 10.] for penalty in ['l1', 'l2'] for weight in ['None', 'balanced']}
    assert actual == expected and len(sensitivity) == 24
    assert sensitivity.filter(regex='split[0-4]_test_score').shape[1] == 5
    assert sensitivity.filter(regex='split[0-4]_test_score').notna().all().all()
    cv = pd.read_csv('results/B_tune_validation/B_cv_manifest.csv')
    assert cv.id.is_unique and set(cv.id) == set(manifest.index[manifest['split'].eq('train')])
    for column in ['lexical_hash', 'split_group']:
        assert cv.groupby(column).validation_fold.nunique().eq(1).all()
    assert set(cv.validation_fold) == set(range(5))
    for kind in ['token', 'char']:
        winner = sensitivity[sensitivity.feature_kind == kind].sort_values('cv_macro_f1_mean', ascending=False).iloc[0]
        assert winner.C == lock['models'][kind]['config']['C']
        assert winner.penalty == lock['models'][kind]['config']['penalty']
        assert winner.class_weight == 'None' and lock['models'][kind]['config']['class_weight'] is None


def check_source_and_shortcut(lock, sample, predictions, metrics):
    """Cross-check seven-source accuracies and fixed-model neutralization deltas."""
    per_source = pd.read_csv('results/B_per_source.csv').set_index('source_dataset')
    assert set(per_source.index) == set(sample.source_dataset)
    for source, group in predictions['char'].groupby('source_dataset'):
        assert int(per_source.loc[source, 'n_samples']) == len(group)
        assert np.isclose(per_source.loc[source, 'accuracy'], group.label.eq(group.prediction).mean())
    shortcut = pd.read_csv('results/B_shortcut.csv').set_index('partition')
    assert set(shortcut.index) == {'validation', 'test'}
    for partition in shortcut.index:
        original = lock['models']['char']['validation_metrics'] if partition == 'validation' else metrics['char']
        neutral = lock['models']['char_neutralized']['validation_metrics'] if partition == 'validation' else metrics['char_neutralized']
        assert np.isclose(shortcut.loc[partition, 'original_macro_f1'], original['macro_f1'])
        assert np.isclose(shortcut.loc[partition, 'neutralized_macro_f1'], neutral['macro_f1'])
        assert np.isclose(shortcut.loc[partition, 'delta_macro_f1'], neutral['macro_f1']-original['macro_f1'])


def check_coefficients(lock, sample, manifest, with_models):
    """Verify ranked weights, review categories and actual training contexts."""
    for filename, model_name in [('B_coefficients.csv', 'char'), ('B_coefficients_token.csv', 'token'),
                                  ('B_coefficients_neutralized.csv', 'char_neutralized')]:
        table = pd.read_csv('results/'+filename, keep_default_na=False)
        assert len(table) == 40 and table.groupby('label').size().to_dict() == {'BENIGN': 20, 'MALICIOUS': 20}
        assert set(table.category) <= {'real API', 'decompiler artifact', 'generic token'}
        assert table.review_note.str.strip().ne('').all() and table.review_method.str.strip().ne('').all()
        assert table.groupby('label')['rank'].apply(lambda ranks: sorted(ranks) == list(range(1, 21))).all()
        for row in table.itertuples(index=False):
            assert (row.coefficient < 0) == (row.label == 'BENIGN')
            for example in json.loads(row.training_contexts):
                assert manifest.loc[example['id'], 'split'] == 'train'
        if not with_models:
            continue
        model = joblib.load(lock['models'][model_name]['path'])
        vectorizer = model.named_steps['tfidf']
        names = vectorizer.get_feature_names_out()
        coefficients = model.named_steps['classifier'].coef_[0]
        weights = dict(zip(names, coefficients))
        ordered = np.argsort(coefficients)
        for label, indices in [('BENIGN', ordered[:20]), ('MALICIOUS', ordered[-20:][::-1])]:
            assert table[table.label == label].sort_values('rank').feature.tolist() == names[indices].tolist()
        for row in table.itertuples(index=False):
            assert np.isclose(row.coefficient, weights[row.feature], atol=1e-12, rtol=0)
            for example in json.loads(row.training_contexts):
                assert row.feature in vectorizer.build_analyzer()(sample.loc[example['id'], 'code'])


def check_error_examples(sample, predictions):
    """Verify five distinct real errors, raw snippets and linear attributions."""
    examples = pd.read_csv('results/B_error_examples.csv', keep_default_na=False)
    assert len(examples) == 5 and examples.id.is_unique
    assert set(examples.error_type) == {'false_positive', 'false_negative'}
    assert examples.review_reason.str.strip().ne('').all()
    for row in examples.itertuples(index=False):
        saved = predictions[row.model].set_index('id').loc[row.id]
        assert row.partition == 'test' and row.label != row.prediction
        assert row.label == saved.label and row.prediction == saved.prediction
        assert np.isclose(row.probability_malicious, saved.probability_malicious)
        assert row.code_excerpt == sample.loc[row.id, 'code']
        assert np.isclose(1/(1+np.exp(-row.reconstructed_logit)), row.probability_malicious, atol=1e-8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--with-models', action='store_true', help='Also verify local fitted weights and coefficients')
    args = parser.parse_args()
    validate(Path(__file__).resolve().parents[1])
    lock, ledger = read_json(LOCK), read_json(LEDGER)
    if args.with_models:
        check_locked_inputs(lock)
    else:
        verify_input_hashes(lock['input_sha256'], source_snapshot=SOURCE_SNAPSHOT)
    assert ledger['lock_sha256'] == sha256(LOCK) and ledger['status'] == 'complete'
    assert ledger['primary_model_selected_before_test'] == lock['primary_model'] == 'char'
    manifest = pd.read_csv('data/split_manifest.csv').set_index('id')
    sample = pd.read_parquet('data/sample.parquet').set_index('id')
    predictions, metrics = check_predictions(lock, ledger, manifest)
    check_cv(lock, manifest)
    check_source_and_shortcut(lock, sample, predictions, metrics)
    check_coefficients(lock, sample, manifest, args.with_models)
    check_error_examples(sample, predictions)
    pilot = read_json('results/B_pilot_validation/B_run.json')
    assert not pilot['test_evaluated'] and (pilot['train_rows'], pilot['evaluation_rows']) == (382, 54)
    print('PASS: B predictions, metrics, 24 CV settings, group isolation, seven sources, coefficients and errors.')
    if args.with_models:
        print('PASS: fitted model hashes, coefficient ranks and training contexts.')


if __name__ == '__main__':
    main()
