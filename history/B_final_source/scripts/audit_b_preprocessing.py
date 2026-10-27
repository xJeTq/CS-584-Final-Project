"""Audit train/validation overlap after B normalization; never score test rows."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from src.eval import evaluate_binary
from src.normalize import normalize_code
from src.train_baselines import load_partitions, sha256


def audit(predictions_path, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    data = load_partitions('data/sample.parquet', 'data/split_manifest.csv')
    # Filter before computing any modeling representation.
    train = data.loc[data['split'] == 'train'].copy()
    validation = data.loc[data['split'] == 'validation'].copy()
    fingerprint = lambda code: hashlib.sha256(normalize_code(code).encode()).hexdigest()
    train['b_hash'] = train.code.map(fingerprint)
    validation['b_hash'] = validation.code.map(fingerprint)
    overlap = validation.b_hash.isin(train.b_hash)
    predictions = pd.read_csv(predictions_path)
    if not predictions.id.is_unique or set(predictions.id) != set(validation.id):
        raise ValueError('Expected one prediction per main validation ID')
    checked = validation[['id', 'label', 'b_hash']].merge(
        predictions.rename(columns={'label': 'predicted_reference'}), on='id',
        validate='one_to_one')
    if not checked.label.eq(checked.predicted_reference).all():
        raise ValueError('Prediction reference labels differ from data')
    unmatched = checked.loc[~checked.b_hash.isin(train.b_hash)]
    nonoverlap_metrics = evaluate_binary(unmatched.label, unmatched.prediction,
                                         unmatched.probability_malicious)
    group_labels = train.groupby('b_hash').label.agg(set)
    disagreement = sum(label not in group_labels[key]
                       for key, label in zip(validation.loc[overlap, 'b_hash'],
                                             validation.loc[overlap, 'label']))
    result = dict(
        manifest_sha256=sha256('data/split_manifest.csv'),
        predictions=str(predictions_path), predictions_sha256=sha256(predictions_path),
        train_rows=len(train), validation_rows=len(validation),
        redundant_normalized_train_rows=int(train.b_hash.duplicated().sum()),
        conflicting_normalized_train_groups=int(train.groupby('b_hash').label.nunique().gt(1).sum()),
        normalized_validation_overlap_rows=int(overlap.sum()),
        normalized_validation_overlap_rate=float(overlap.mean()),
        overlapping_validation_rows_without_same_label_in_train=int(disagreement),
        nonoverlap_validation_metrics=nonoverlap_metrics,
        test_evaluated=False,
        limitations='Exact B-normalized input equality only; semantic near duplicates may remain. '
                    'This diagnostic does not modify partitions. Consult DATA_VERSION.json and '
                    'B_cv_manifest.csv for the active grouped split/CV policy. Source/style '
                    'confounding and cohort-label limitations remain.')
    output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--predictions', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    audit(args.predictions, args.output)
