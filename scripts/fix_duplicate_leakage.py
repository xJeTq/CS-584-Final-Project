"""Rebuild the v3 data from the verified first-stage snapshot in a new directory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from src.load_sban import profile, sample_sources
from src.prepare_splits import correct_partitions
from src.experiment_io import sha256

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'model-input-v3'
DATE = '2026-10-26'


def build(snapshot, destination):
    old_version = json.loads((snapshot/'data/DATA_VERSION.json').read_text())
    before = pd.read_parquet(snapshot/'data/sample.parquet')
    old_manifest = pd.read_csv(snapshot/'data/split_manifest.csv')
    # Refuse a mixed or accidentally edited historical snapshot.
    original_audit = json.loads((snapshot/'results/A_audit.json').read_text())
    for name, expected in original_audit['artifact_sha256'].items():
        if sha256(snapshot/name) != expected:
            raise ValueError(f'Historical input checksum mismatch: {name}')
    current, manifest, removed, lineage = correct_partitions(before, old_manifest)
    data, results = destination/'data', destination/'results/data_v3'
    data.mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)
    current.to_parquet(data/'sample.parquet', index=False)
    pilot = sample_sources(current, 70)
    pilot.to_parquet(data/'pilot.parquet', index=False)
    manifest.to_csv(data/'split_manifest.csv', index=False)
    removed.to_csv(results/'D_duplicate_exclusions.csv', index=False)
    lineage.to_csv(results/'D_id_mapping.csv', index=False)
    old_removed = pd.read_csv(snapshot/'results/A_duplicate_exclusions.csv')
    remap = lineage.set_index('id').representative_id
    old_removed['previous_representative_id'] = old_removed.representative_id
    old_removed['representative_id'] = old_removed.representative_id.map(remap)
    assert old_removed.representative_id.notna().all()
    old_removed.to_csv(results/'D_prior_duplicate_mapping.csv', index=False)
    profile(current, results, write_style_review=False)
    for path in list(results.glob('A_*')):
        path.rename(path.with_name(path.name.replace('A_', 'D_', 1)))
    join = current.groupby('source_dataset').agg(
        rows=('id', 'size'), nld_present=('nl_description', lambda values: values.notna().sum()),
        evidence_present=('evidence', lambda values: values.notna().sum()))
    join.to_csv(results/'D_join_coverage.csv')
    for path in results.glob('D_*.csv'):
        if path.name not in {'D_duplicate_exclusions.csv', 'D_id_mapping.csv', 'D_prior_duplicate_mapping.csv'}:
            shutil.copy2(path, data/path.name.replace('D_', 'V3_', 1))
    checks = {}
    for column in ['code_hash', 'lexical_hash', 'split_group']:
        for split in ['split', 'held_out_split']:
            checks[f'{column}_{split}_crossing_groups'] = int(
                manifest.groupby(column)[split].nunique().gt(1).sum())
    assert not any(checks.values()), checks
    assert current.lexical_hash.is_unique
    assert lineage.loc[lineage.old_split.eq('validation'), 'new_split'].eq('validation').all()
    audit = dict(
        version=VERSION, date=DATE, seed=42, previous_version=old_version['version'],
        input_sha256=sha256(snapshot/'data/sample.parquet'),
        previous_manifest_sha256=sha256(snapshot/'data/split_manifest.csv'),
        input_rows=len(before), rows=len(current), lexical_duplicates_removed=len(removed),
        legacy_whitespace_duplicates_previously_removed=original_audit['duplicates_removed'],
        conflicting_lexical_or_neutralized_groups=0,
        unique_lexical_hashes=int(current.lexical_hash.nunique()),
        neutralized_groups=int(current.split_group.nunique()),
        pilot_rows=len(pilot), source_counts=current.source_dataset.value_counts().to_dict(),
        label_counts={str(key): int(value) for key, value in current.label.value_counts().items()},
        split_counts=manifest['split'].value_counts().to_dict(),
        split_class_counts=pd.crosstab(manifest['split'], manifest.label).to_dict(),
        held_out_split_counts=manifest.held_out_split.value_counts().to_dict(),
        held_out_sources=['ExeBench', 'Dike'], leakage_checks=checks,
        former_validation_rows_assigned_to_test=int(
            (lineage.old_split.eq('validation') & lineage.new_split.eq('test')).sum()),
        retained_raw_code_unchanged=bool(current.code.equals(
            before.set_index('id').loc[current.id, 'code'].reset_index(drop=True))),
        raw_archive_reingested=False,
        limitations=[
            'Migration begins from A v2 representatives, not the original archive; '
            'its earlier whitespace-inside-literal equivalence cannot be undone here.',
            'Token/neutralized-identifier equivalence is not semantic clone detection.',
            'Cohort labels and source/style confounding remain unchanged.',
            'Old models/results are superseded; new CV and training are required.'],
        artifact_sha256={str(path.relative_to(destination)): sha256(path)
                         for path in [data/'sample.parquet', data/'pilot.parquet',
                                      data/'split_manifest.csv', *sorted(results.glob('*')),
                                      *sorted(data.glob('V3_*'))]})
    (results/'D_repair.json').write_text(json.dumps(audit, indent=2)+'\n')
    version = dict(
        version=VERSION, date=DATE, status='duplicate leakage corrected; team review pending',
        previous_version=old_version['version'], snapshot='history/member-a-core-v2',
        seed=42, cap=2000, label_mapping={'BENIGN': 0, 'MALICIOUS': 1},
        rows=len(current), pilot_rows=len(pilot),
        manifest_sha256=sha256(data/'split_manifest.csv'),
        archive_sha256=old_version['archive_sha256'], audit='results/data_v3/D_repair.json',
        profiles='results/data_v3', deduplication='SHA-256 of comment-free C/C++ token sequences; literals preserved',
        split_group='SHA-256 of neutralized comment-free token sequences',
        split_policy='Preserve existing holdout groups: validation > test > train; seed-42 representatives',
        cv_policy='StratifiedGroupKFold, 5 folds, seed 42, split_group',
        formal_team_freeze_recorded=False)
    (data/'DATA_VERSION.json').write_text(json.dumps(version, indent=2)+'\n')
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, default=ROOT/'history/member-a-core-v2')
    parser.add_argument('--destination', type=Path, required=True, help='New output directory')
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=False)
    result = build(args.snapshot.resolve(), args.destination.resolve())
    print(f"Prepared {result['rows']:,} samples in {args.destination}")


if __name__ == '__main__':
    main()
