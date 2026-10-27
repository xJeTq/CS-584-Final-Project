"""Integrity checks for the corrected shared model-input-v3 data."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from src.load_sban import lexical_hash, normalized_hash
from src.prepare_splits import split_group_hash


def validate(root):
    root = Path(root)
    version = json.loads((root/'data/DATA_VERSION.json').read_text())
    audit = json.loads((root/version['audit']).read_text())
    for path, expected in audit['artifact_sha256'].items():
        assert hashlib.sha256((root/path).read_bytes()).hexdigest() == expected, path
    sample = pd.read_parquet(root/'data/sample.parquet')
    pilot = pd.read_parquet(root/'data/pilot.parquet')
    manifest = pd.read_csv(root/'data/split_manifest.csv')
    assert len(sample) == version['rows'] == audit['rows']
    assert len(pilot) == version['pilot_rows'] and set(pilot.id) <= set(sample.id)
    assert pilot.groupby('source_dataset').size().eq(70).all()
    assert sample.id.is_unique and manifest.id.is_unique and set(sample.id) == set(manifest.id)
    assert set(sample.label) == {0, 1} and sample.groupby('source_dataset').label.nunique().eq(1).all()
    assert sample.lexical_hash.is_unique
    for field, function in [('code_hash', normalized_hash), ('lexical_hash', lexical_hash),
                            ('split_group', split_group_hash)]:
        assert sample.code.map(function).equals(sample[field]), field
        assert sample[field].tolist() == manifest.set_index('id').loc[sample.id, field].tolist()
        for split in ['split', 'held_out_split']:
            assert manifest.groupby(field)[split].nunique().eq(1).all(), (field, split)
    for split in ['split', 'held_out_split']:
        assert set(manifest[split]) == {'train', 'validation', 'test'}
        assert manifest.groupby(split).label.nunique().eq(2).all()
    # Repair preserves existing boundaries; integer-perfect ratios would require
    # reshuffling already-observed validation into a new test set.
    for _, group in manifest.groupby('label'):
        for split, target in [('train', .8), ('validation', .1), ('test', .1)]:
            assert abs(group['split'].eq(split).mean()-target) < .02
    held = sample.source_memberships.map(lambda value: bool(
        set(json.loads(value)) & set(audit['held_out_sources'])))
    assert manifest.set_index('id').loc[sample.loc[held, 'id'], 'held_out_split'].eq('test').all()
    lineage = pd.read_csv(root/'results/data_v3/D_id_mapping.csv')
    removed = pd.read_csv(root/'results/data_v3/D_duplicate_exclusions.csv')
    assert len(lineage) == audit['input_rows'] and len(removed) == audit['lexical_duplicates_removed']
    assert len(sample)+len(removed) == len(lineage)
    assert set(lineage.representative_id) == set(sample.id)
    assert lineage.loc[lineage.old_split.eq('validation'), 'new_split'].eq('validation').all()
    assert audit['retained_raw_code_unchanged'] and not any(audit['leakage_checks'].values())
    snapshot = root/version['snapshot']
    if snapshot.exists():
        legacy = json.loads((snapshot/'results/A_audit.json').read_text())
        for path, expected in legacy['artifact_sha256'].items():
            assert hashlib.sha256((snapshot/path).read_bytes()).hexdigest() == expected, path
        old = pd.read_parquet(snapshot/'data/sample.parquet').set_index('id')
        assert sample.code.tolist() == old.loc[sample.id, 'code'].tolist()
    print(f'PASS: {len(sample):,} v3 rows; {len(removed)} added lexical exclusions; '
          'zero base/neutralized group crossings; original validation boundary preserved; '
          'raw code, lineage and artifact checksums verified.')
