"""Member B CLI: pilot, validation baselines/shortcut diagnostics, training-only CV.

Examples: python -m src.train_baselines --stage pilot
          python -m src.train_baselines --stage baselines
          python -m src.train_baselines --stage tune
Defaults never evaluate the final test partition. Output directories are immutable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
import tempfile
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold

from src.eval import evaluate_binary
from src.features import build_pipeline
from src.load_sban import normalized_hash, lexical_hash
from src.normalize import normalize_code, normalize_neutralized
from src.prepare_splits import split_group_hash


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_partitions(data_path, manifest_path):
    """Join A's manifest by ID; reject mismatched versions or metadata."""
    data = pd.read_parquet(data_path)
    manifest = pd.read_csv(manifest_path)
    required = {'id', 'source_dataset', 'label', 'code_hash'}
    if not required | {'code'} <= set(data) or not required | {'split'} <= set(manifest):
        raise ValueError('Missing canonical fields or manifest split')
    if not data.id.is_unique or not manifest.id.is_unique:
        raise ValueError('IDs must be unique')
    if not data.id.isin(manifest.id).all():
        raise ValueError('Dataset IDs missing from manifest')
    aligned = manifest.set_index('id').loc[data.id]
    for column in ('source_dataset', 'label', 'code_hash'):
        if data[column].tolist() != aligned[column].tolist():
            raise ValueError(f'Dataset/manifest mismatch: {column}')
    if not data.code.map(lambda x: isinstance(x, str) and bool(x.strip())).all():
        raise ValueError('Code must be nonempty text')
    if not data.label.isin([0, 1]).all():
        raise ValueError('Expected numeric labels 0/1')
    if not data.code.map(normalized_hash).equals(data.code_hash):
        raise ValueError('Stored code hash does not match code')
    if 'split_group' not in data and not data.code_hash.is_unique:
        raise ValueError('Duplicate code hashes in dataset')
    if 'split_group' in data:
        for column, function in [('lexical_hash', lexical_hash), ('split_group', split_group_hash)]:
            if column not in manifest or data[column].tolist() != aligned[column].tolist():
                raise ValueError(f'Dataset/manifest mismatch: {column}')
            if not data.code.map(function).equals(data[column]):
                raise ValueError(f'Code representation mismatch: {column}')
            if manifest.groupby(column)['split'].nunique().gt(1).any():
                raise ValueError(f'Preprocessed code crosses partitions: {column}')
        if not data.lexical_hash.is_unique:
            raise ValueError('Duplicate comment-free token sequences in dataset')
    if not set(manifest['split']) == {'train', 'validation', 'test'}:
        raise ValueError('Expected train/validation/test manifest')
    if manifest.groupby('code_hash')['split'].nunique().max() > 1:
        raise ValueError('Duplicate code crosses manifest partitions')
    return data.merge(manifest[['id', 'split']], on='id', validate='one_to_one')


def fit_checked(model, code, labels):
    with warnings.catch_warnings():
        warnings.simplefilter('error', ConvergenceWarning)
        start = time.perf_counter()
        model.fit(code, labels)
    return time.perf_counter() - start


def score(model, rows):
    # Explicit class-1 column: compatible with Member C's probability contract.
    index = list(model.classes_).index(1)
    probabilities = model.predict_proba(rows.code)[:, index]
    predictions = (probabilities >= .5).astype(int)
    return evaluate_binary(rows.label, predictions, probabilities), probabilities, predictions


def flat_metrics(metrics):
    result = {key: value for key, value in metrics.items() if key != 'confusion_matrix'}
    result.update(zip(('tn', 'fp', 'fn', 'tp'), np.asarray(metrics['confusion_matrix']).ravel().tolist()))
    return result


def preprocessing_overlap(train, evaluation, normalizer):
    known = set(train.code.map(normalizer))
    return int(evaluation.code.map(normalizer).isin(known).sum())


def diagnostics(model, rows, metrics, probabilities, predictions, output, prefix):
    """Source errors and coefficients are diagnostics, not verified explanations."""
    detail = rows[['id', 'source_dataset', 'label']].copy()
    detail['probability_malicious'] = probabilities
    detail['prediction'] = predictions
    detail.to_csv(output / f'{prefix}_predictions.csv', index=False)
    sources = []
    for source, group in detail.groupby('source_dataset'):
        source_metrics = evaluate_binary(group.label, group.prediction,
                                         group.probability_malicious)
        sources.append(dict(source_dataset=source, **flat_metrics(source_metrics)))
    pd.DataFrame(sources).to_csv(output / f'{prefix}_per_source.csv', index=False)
    # Alternate FP/FN by confidence so both directions appear if available.
    errors = detail.loc[detail.label != detail.prediction].copy()
    errors['error_type'] = np.where(errors.label == 0, 'false_positive', 'false_negative')
    errors['confidence'] = np.maximum(errors.probability_malicious, 1-errors.probability_malicious)
    errors = errors.sort_values(['confidence', 'id'], ascending=[False, True])
    selected = []
    groups = {name: group.index.tolist() for name, group in errors.groupby('error_type')}
    while len(selected) < 5 and any(groups.values()):
        for name in ('false_positive', 'false_negative'):
            if groups.get(name) and len(selected) < 5:
                selected.append(groups[name].pop(0))
    errors = errors.loc[selected].copy()
    code = rows.set_index('id').code
    errors['code_excerpt'] = errors.id.map(code).str.slice(0, 1500)
    errors['review_reason'] = ''
    errors.to_csv(output / f'{prefix}_errors.csv', index=False)

    names = model.named_steps['tfidf'].get_feature_names_out()
    coefficients = model.named_steps['classifier'].coef_[0]
    indices = np.argsort(coefficients)
    top = []
    for label, chosen in [('BENIGN', indices[:20]), ('MALICIOUS', indices[-20:][::-1])]:
        for rank, index in enumerate(chosen, 1):
            top.append(dict(label=label, rank=rank, feature=names[index],
                            coefficient=float(coefficients[index]), category='', review_note=''))
    pd.DataFrame(top).to_csv(output / f'{prefix}_coefficients.csv', index=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from sklearn.metrics import ConfusionMatrixDisplay
    fig, ax = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay(np.array(metrics['confusion_matrix']),
                           display_labels=['BENIGN', 'MALICIOUS']).plot(ax=ax, colorbar=False)
    ax.set_title(f'{prefix}: {model.named_steps["tfidf"].analyzer}')
    fig.tight_layout()
    fig.savefig(output / f'{prefix}_confusion_matrix.png', dpi=160)
    plt.close(fig)


def training_folds(train, seed=42):
    """Keep preprocessed-code groups together in every CV fold."""
    if 'split_group' in train:
        splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        folds = list(splitter.split(train.code, train.label, train.split_group))
        for fit, validation in folds:
            if set(train.iloc[fit].split_group) & set(train.iloc[validation].split_group):
                raise ValueError('Preprocessed group crosses CV fold')
    else:
        # Legacy data may be inspected, but must be corrected before new tuning.
        raise ValueError('Missing split_group; run scripts/fix_duplicate_leakage.py first')
    return folds


def tune(train, args, output, provenance):
    cv = training_folds(train, args.seed)
    fold_table = train[['id', 'label', 'lexical_hash', 'split_group']].copy()
    fold_table['validation_fold'] = -1
    for fold, (_, validation) in enumerate(cv):
        fold_table.iloc[validation, fold_table.columns.get_loc('validation_fold')] = fold
    fold_table.to_csv(output / 'B_cv_manifest.csv', index=False)
    selection, tables = {}, []
    for kind in args.features:
        print(f'Five-fold training-only CV: {kind}', flush=True)
        grid = GridSearchCV(
            build_pipeline(kind, seed=args.seed, max_features=args.max_features),
            {'classifier__C': [.1, 1., 10.], 'classifier__penalty': ['l1', 'l2'],
             'classifier__class_weight': [None, 'balanced']},
            scoring='f1_macro', cv=cv, refit=False, n_jobs=1, error_score='raise')
        with tempfile.TemporaryDirectory(prefix='cs584-cv-') as cache, warnings.catch_warnings():
            warnings.simplefilter('error', ConvergenceWarning)
            # Cache each fold's fitted vectorizer across LR settings; folds never
            # share fitted vocabularies/IDF. Temporary matrices are removed on exit.
            grid.estimator.set_params(memory=cache)
            grid.fit(train.code, train.label)
        table = pd.DataFrame(grid.cv_results_)
        table.insert(0, 'feature_kind', kind)
        table.to_csv(output / f'B_{kind}_cv.csv', index=False)
        tables.append(table)
        selection[kind] = {key.removeprefix('classifier__'): value
                           for key, value in grid.best_params_.items()}
        print(f'{kind}: CV macro-F1={grid.best_score_:.6f}, {selection[kind]}', flush=True)
    pd.concat(tables, ignore_index=True).to_csv(output / 'B_sensitivity.csv', index=False)
    (output / 'B_selection.json').write_text(json.dumps(
        dict(provenance=provenance, configs=selection), indent=2)+'\n')


def run(args):
    dataset = Path(args.data or ('data/pilot.parquet' if args.stage == 'pilot'
                                else 'data/sample.parquet'))
    output = Path(args.output or f'results/B_{args.stage}_{args.partition}')
    if output.exists():
        raise FileExistsError(f'{output} exists; choose a new --output to preserve the run')
    if args.stage == 'pilot' and args.partition == 'test':
        raise ValueError('Pilot is a smoke run; use validation')
    if args.stage == 'tune' and args.partition != 'validation':
        raise ValueError('CV does not use test; leave --partition at validation')
    data = load_partitions(dataset, args.manifest)
    train = data.loc[data['split'] == 'train'].copy()
    evaluation = data.loc[data['split'] == args.partition].copy()
    if set(train.label) != {0, 1} or set(evaluation.label) != {0, 1}:
        raise ValueError('Both classes required in training and evaluation')
    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    provenance = dict(dataset=str(dataset), dataset_sha256=sha256(dataset),
                      manifest=str(args.manifest), manifest_sha256=sha256(args.manifest),
                      seed=args.seed, max_features=args.max_features,
                      code_sha256={str(path): sha256(path) for path in
                                   sorted(Path('src').glob('*.py'))},
                      base_commit=commit, python=sys.version, sklearn=sklearn.__version__,
                      platform=platform.platform(), train_rows=len(train),
                      partition=args.partition, evaluation_rows=len(evaluation),
                      test_evaluated=args.partition == 'test', threshold=.5,
                      data_version=json.loads(Path('data/DATA_VERSION.json').read_text()))
    provenance['class_counts'] = {
        'train': {str(k): int(v) for k, v in train.label.value_counts().items()},
        args.partition: {str(k): int(v) for k, v in evaluation.label.value_counts().items()}}
    configs = {kind: dict(C=1., penalty='l2', class_weight=None) for kind in args.features}
    if args.selection:
        selected = json.loads(Path(args.selection).read_text())
        for key in ('dataset_sha256', 'manifest_sha256', 'seed', 'max_features', 'code_sha256'):
            if selected['provenance'][key] != provenance[key]:
                raise ValueError(f'CV selection belongs to a different run input: {key}')
        configs = {kind: selected['configs'][kind] for kind in args.features}
        provenance['selection_sha256'] = sha256(args.selection)
    output.mkdir(parents=True)
    (output / 'B_run.json').write_text(json.dumps(provenance, indent=2)+'\n')
    if args.stage == 'tune':
        tune(train, args, output, provenance)
        return
    records, models, all_metrics = [], {}, {}
    for kind in args.features:
        model = build_pipeline(kind, **configs[kind], seed=args.seed,
                               max_features=args.max_features)
        print(f'Train {kind} on {len(train)} rows; evaluate {len(evaluation)} {args.partition} rows', flush=True)
        seconds = fit_checked(model, train.code, train.label)
        metrics, probabilities, predictions = score(model, evaluation)
        record = dict(feature_kind=kind, partition=args.partition, **configs[kind],
                      train_rows=len(train), n_features=len(model.named_steps['tfidf'].vocabulary_),
                      fit_seconds=seconds, **flat_metrics(metrics))
        records.append(record)
        models[kind] = (model, metrics, probabilities, predictions)
        all_metrics[kind] = metrics
        print(f'{kind}: macro-F1={metrics["macro_f1"]:.6f}, accuracy={metrics["accuracy"]:.6f}', flush=True)
    name = 'B_pilot.csv' if args.stage == 'pilot' else f'B_{args.partition}_baselines.csv'
    pd.DataFrame(records).to_csv(output / name, index=False)
    (output / 'B_metrics.json').write_text(json.dumps(all_metrics, indent=2)+'\n')
    if args.stage == 'pilot':
        return
    if args.partition == 'test':
        # Test performance must not select the model or trigger another retraining.
        for kind, (model, metrics, probabilities, predictions) in models.items():
            diagnostics(model, evaluation, metrics, probabilities, predictions,
                        output, f'B_test_{kind}')
        return
    best = max(args.features, key=lambda kind: models[kind][1]['macro_f1'])
    model, metrics, probabilities, predictions = models[best]
    diagnostics(model, evaluation, metrics, probabilities, predictions, output, 'B_validation_best')
    neutral = build_pipeline(best, **configs[best], seed=args.seed, neutralized=True,
                             max_features=args.max_features)
    seconds = fit_checked(neutral, train.code, train.label)
    neutral_metrics, neutral_probs, neutral_preds = score(neutral, evaluation)
    diagnostics(neutral, evaluation, neutral_metrics, neutral_probs, neutral_preds,
                output, 'B_validation_neutralized')
    shortcut = dict(feature_kind=best, partition='validation', config=configs[best],
                    original_macro_f1=metrics['macro_f1'],
                    neutralized_macro_f1=neutral_metrics['macro_f1'],
                    delta_macro_f1=neutral_metrics['macro_f1']-metrics['macro_f1'],
                    neutralized_fit_seconds=seconds,
                    train_changed_rows=int(train.code.map(normalize_code).ne(
                        train.code.map(normalize_neutralized)).sum()),
                    validation_changed_rows=int(evaluation.code.map(normalize_code).ne(
                        evaluation.code.map(normalize_neutralized)).sum()),
                    normalized_validation_overlap_rows=preprocessing_overlap(train, evaluation, normalize_code),
                    neutralized_validation_overlap_rows=preprocessing_overlap(train, evaluation, normalize_neutralized))
    pd.DataFrame([shortcut]).to_csv(output / 'B_shortcut.csv', index=False)
    print(f'Best validation model: {best}; neutralized macro-F1={neutral_metrics["macro_f1"]:.6f}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['pilot', 'baselines', 'tune'], default='pilot')
    parser.add_argument('--data')
    parser.add_argument('--manifest', default='data/split_manifest.csv')
    parser.add_argument('--output')
    parser.add_argument('--features', nargs='+', choices=['token', 'char'], default=['token', 'char'])
    parser.add_argument('--partition', choices=['validation', 'test'], default='validation')
    parser.add_argument('--selection', help='B_selection.json produced by training-only CV')
    parser.add_argument('--max-features', type=int, default=100_000)
    parser.add_argument('--seed', type=int, default=42)
    run(parser.parse_args())


if __name__ == '__main__':
    main()
