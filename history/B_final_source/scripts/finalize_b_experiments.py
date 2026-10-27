"""Lock validated B models, then evaluate each locked configuration on test once.

python scripts/finalize_b_experiments.py prepare
python scripts/finalize_b_experiments.py test
Models stay local/ignored. No report or bibliography is modified.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import joblib
import numpy as np
import pandas as pd

from src.features import build_pipeline
from src.train_baselines import (diagnostics, fit_checked, flat_metrics,
                                 load_partitions, score, sha256)

ROOT = Path(__file__).resolve().parents[1]
LOCK = Path('results/B_experiment_lock.json')
LEDGER = Path('results/B_test_ledger.json')
PRETEST = Path('results/B_pretest')
FINAL = Path('results/B_final_test')
MODELS = Path('artifacts/B_models')


def write_json(path, value, exclusive=False):
    path = Path(path)
    if exclusive:
        with path.open('x') as stream:
            stream.write(json.dumps(value, indent=2)+'\n')
    else:
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(value, indent=2)+'\n')
        temporary.replace(path)


def check_locked_inputs(lock):
    for path, expected in lock['input_sha256'].items():
        if sha256(path) != expected:
            raise ValueError(f'Locked experiment input changed: {path}')
    for name, item in lock['models'].items():
        if sha256(item['path']) != item['sha256']:
            raise ValueError(f'Locked model changed: {name}')


def reserve_model_evaluation(ledger, name):
    """A started evaluation cannot be silently rerun after failure or completion."""
    if name in ledger['models']:
        raise FileExistsError(f'Test evaluation already reserved: {name}')
    ledger['models'][name] = dict(status='started', metric_evaluations=0)


def export_sensitivity():
    raw = pd.read_csv('results/B_tune_validation/B_sensitivity.csv')
    columns = {'param_classifier__C': 'C', 'param_classifier__penalty': 'penalty',
               'param_classifier__class_weight': 'class_weight',
               'mean_test_score': 'cv_macro_f1_mean', 'std_test_score': 'cv_macro_f1_std',
               'mean_fit_time': 'mean_fit_seconds'}
    table = raw[['feature_kind', *columns, *[f'split{i}_test_score' for i in range(5)]]].rename(columns=columns)
    table['class_weight'] = table.class_weight.fillna('None')
    table.to_csv('results/B_sensitivity.csv', index=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    settings = [('l1', 'None'), ('l2', 'None'), ('l1', 'balanced'), ('l2', 'balanced')]
    for axis, kind in zip(axes, ['token', 'char']):
        for index, (penalty, weight) in enumerate(settings):
            part = table[(table.feature_kind == kind) & (table.penalty == penalty)
                         & (table.class_weight == weight)].sort_values('C')
            axis.bar(np.arange(3)+(index-1.5)*.19, part.cv_macro_f1_mean, width=.19,
                     yerr=part.cv_macro_f1_std, capsize=2,
                     label=f'{penalty.upper()}, {weight}')
        axis.set(xticks=np.arange(3), xticklabels=['0.1', '1', '10'], xlabel='C',
                 title=f'{kind.capitalize()} TF-IDF', ylim=(.89, 1.005))
        axis.grid(axis='y', alpha=.2)
    axes[0].set_ylabel('Grouped five-fold macro-F1 (mean +/- fold SD)')
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc='lower center', ncol=4, frameon=False)
    figure.tight_layout(rect=(0, .1, 1, 1))
    figure.savefig('results/B_sensitivity.png', dpi=160)
    plt.close(figure)


def prepare():
    if LOCK.exists() or PRETEST.exists() or MODELS.exists() or LEDGER.exists() or FINAL.exists():
        raise FileExistsError('Preparation/final evaluation already exists; preserve this experiment')
    selection_path = Path('results/B_tune_validation/B_selection.json')
    selection = json.loads(selection_path.read_text())
    provenance = selection['provenance']
    for key, path in [('dataset_sha256', 'data/sample.parquet'),
                      ('manifest_sha256', 'data/split_manifest.csv')]:
        if sha256(path) != provenance[key]:
            raise ValueError(f'CV selection input changed: {path}')
    for path, expected in provenance['code_sha256'].items():
        if sha256(path) != expected:
            raise ValueError(f'CV source changed: {path}')
    data = load_partitions('data/sample.parquet', 'data/split_manifest.csv')
    train = data[data['split'] == 'train']
    validation = data[data['split'] == 'validation']
    reference = json.loads(Path('results/B_baselines_validation/B_metrics.json').read_text())
    shortcut = pd.read_csv('results/B_baselines_validation/B_shortcut.csv').iloc[0]
    # Selection is determined before any test probabilities or metrics are computed.
    primary = max(['token', 'char'], key=lambda kind: reference[kind]['macro_f1'])
    PRETEST.mkdir()
    MODELS.mkdir(parents=True)
    model_info, metric_records = {}, []
    for name, kind, neutralized in [('token', 'token', False), ('char', 'char', False),
                                    (f'{primary}_neutralized', primary, True)]:
        config = selection['configs'][kind]
        model = build_pipeline(kind, **config, seed=42, neutralized=neutralized,
                               max_features=provenance['max_features'])
        fit_seconds = fit_checked(model, train.code, train.label)
        metrics, probabilities, predictions = score(model, validation)
        expected = float(shortcut.neutralized_macro_f1) if neutralized else reference[kind]['macro_f1']
        if not np.isclose(metrics['macro_f1'], expected, atol=1e-12, rtol=0):
            raise ValueError(f'Validation reproduction failed: {name}')
        diagnostics(model, validation, metrics, probabilities, predictions,
                    PRETEST, f'B_validation_{name}')
        path = MODELS/f'{name}.joblib'
        joblib.dump(model, path, compress=3)
        model_info[name] = dict(path=str(path), sha256=sha256(path), feature_kind=kind,
                               neutralized=neutralized, config=config,
                               n_features=len(model.named_steps['tfidf'].vocabulary_),
                               fit_seconds=fit_seconds, validation_metrics=metrics)
        metric_records.append(dict(model=name, partition='validation', **flat_metrics(metrics)))
        print(f'Prepared {name}: reproduced validation macro-F1={metrics["macro_f1"]:.6f}', flush=True)
    pd.DataFrame(metric_records).to_csv(PRETEST/'B_validation.csv', index=False)
    export_sensitivity()
    inputs = {path: sha256(path) for path in [
        'data/sample.parquet', 'data/split_manifest.csv', 'data/DATA_VERSION.json',
        str(selection_path), 'results/B_baselines_validation/B_metrics.json',
        'results/B_tune_validation/B_cv_manifest.csv',
        'scripts/finalize_b_experiments.py', *provenance['code_sha256']]}
    write_json(LOCK, dict(
        date='2026-10-26', scope='B local final experiment freeze',
        authorization='User requested completion of remaining B experiments and analysis in this chat.',
        formal_team_signoff_claimed=False, data_version='model-input-v3',
        seed=42, threshold=.5, primary_model=primary,
        selection_rule='Each family: highest mean grouped training-CV macro-F1; '
                       'primary family: highest validation macro-F1; no test-based selection.',
        training_rows=len(train), validation_rows=len(validation),
        test_rows=int(data['split'].eq('test').sum()), train_plus_validation_refit=False,
        input_sha256=inputs, models=model_info,
        error_sampling_rule='Use primary-model test errors, alternating FP/FN by confidence; '
                            'supplement with distinct token-model test errors, then validation '
                            'errors if necessary; annotate model/partition for every example.',
        test_evaluated=False), exclusive=True)
    print(f'Wrote {LOCK}; primary={primary}; test is still unscored.', flush=True)


def final_test():
    lock = json.loads(LOCK.read_text())
    check_locked_inputs(lock)
    if LEDGER.exists() or FINAL.exists():
        raise FileExistsError('Test already started/completed; audit saved predictions instead of rerunning')
    data = load_partitions('data/sample.parquet', 'data/split_manifest.csv')
    test = data[data['split'] == 'test']
    ledger = dict(date='2026-10-26', lock_sha256=sha256(LOCK),
                  manifest_sha256=sha256('data/split_manifest.csv'), status='started', models={})
    write_json(LEDGER, ledger, exclusive=True)
    FINAL.mkdir()
    records, metrics_by_model = [], {}
    for name, item in lock['models'].items():
        reserve_model_evaluation(ledger, name)
        write_json(LEDGER, ledger)
        model = joblib.load(item['path'])
        metrics, probabilities, predictions = score(model, test)
        # Preserve scored probabilities immediately; failed later formatting must
        # be repaired from this file rather than evaluating the model again.
        saved = test[['id', 'source_dataset', 'label']].copy()
        saved['probability_malicious'] = probabilities
        saved['prediction'] = predictions
        saved.to_csv(FINAL/f'B_test_{name}_predictions.csv', index=False)
        write_json(FINAL/f'B_test_{name}_metrics.json', metrics)
        ledger['models'][name] = dict(status='scored', metric_evaluations=1,
                                     model_sha256=item['sha256'],
                                     predictions_sha256=sha256(FINAL/f'B_test_{name}_predictions.csv'))
        write_json(LEDGER, ledger)
        diagnostics(model, test, metrics, probabilities, predictions, FINAL, f'B_test_{name}')
        metrics_by_model[name] = metrics
        records.append(dict(model=name, feature_kind=item['feature_kind'],
                            neutralized=item['neutralized'], partition='test',
                            data_version=lock['data_version'], seed=42, threshold=.5,
                            C=item['config']['C'], penalty=item['config']['penalty'],
                            class_weight='None' if item['config']['class_weight'] is None
                            else item['config']['class_weight'],
                            train_rows=lock['training_rows'], n_features=item['n_features'],
                            **flat_metrics(metrics)))
        ledger['models'][name]['status'] = 'complete'
        write_json(LEDGER, ledger)
        print(f'Final test {name}: macro-F1={metrics["macro_f1"]:.6f}, '
              f'accuracy={metrics["accuracy"]:.6f}', flush=True)
    table = pd.DataFrame(records)
    table.to_csv(FINAL/'B_all_test_models.csv', index=False)
    table.loc[~table.neutralized].to_csv('results/B_baselines.csv', index=False)
    primary = lock['primary_model']
    import shutil
    shutil.copy2(FINAL/f'B_test_{primary}_per_source.csv', 'results/B_per_source.csv')
    shutil.copy2(FINAL/f'B_test_{primary}_confusion_matrix.png', 'results/B_confusion_matrix.png')
    shortcut_rows = []
    for partition in ['validation', 'test']:
        original = lock['models'][primary]['validation_metrics'] if partition == 'validation' else metrics_by_model[primary]
        neutral = lock['models'][f'{primary}_neutralized']['validation_metrics'] if partition == 'validation' else metrics_by_model[f'{primary}_neutralized']
        shortcut_rows.append(dict(partition=partition, feature_kind=primary,
                                  original_macro_f1=original['macro_f1'],
                                  neutralized_macro_f1=neutral['macro_f1'],
                                  delta_macro_f1=neutral['macro_f1']-original['macro_f1'],
                                  original_accuracy=original['accuracy'], neutralized_accuracy=neutral['accuracy'],
                                  model_config_locked_before_test=True))
    pd.DataFrame(shortcut_rows).to_csv('results/B_shortcut.csv', index=False)
    ledger['status'] = 'complete'
    ledger['primary_model_selected_before_test'] = primary
    write_json(LEDGER, ledger)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['prepare', 'test'])
    args = parser.parse_args()
    if Path.cwd() != ROOT:
        raise SystemExit('Run from the repository root')
    prepare() if args.stage == 'prepare' else final_test()
