"""Leakage correction for a versioned, already-ingested SBAN sample.

Deduplicate by comment-free lexer tokens; literals remain intact. Reserve whole
neutralized-token groups in existing validation/test partitions before training.
No prediction, score, explanation or evidence field influences selection.
"""
from __future__ import annotations

import hashlib
import json

import pandas as pd

from src.load_sban import lexical_hash, make_splits
from src.normalize import neutralize_decompiler_names


def split_group_hash(code: str) -> str:
    return lexical_hash(neutralize_decompiler_names(code))


def correct_partitions(data, manifest, seed=42, held_out=('ExeBench', 'Dike')):
    """Return raw-code representatives, a manifest, exclusions and full lineage.

    Validation takes precedence over test because its outcomes have already been
    inspected. Test then takes precedence over training. This never promotes an
    evaluated validation group into test; affected training duplicates are removed
    from future training. Ratios stay near the original 80/10/10, not forced exact.
    """
    if not data.id.is_unique or not manifest.id.is_unique or set(data.id) != set(manifest.id):
        raise ValueError('Input sample/manifest IDs must match one-to-one')
    base = data.copy().reset_index(drop=True)
    aligned = manifest.set_index('id').loc[base.id]
    for column in ('source_dataset', 'label', 'code_hash'):
        if base[column].tolist() != aligned[column].tolist():
            raise ValueError(f'Input manifest mismatch: {column}')
    if set(aligned['split']) != {'train', 'validation', 'test'}:
        raise ValueError('Expected the original three partitions')
    base['old_split'] = aligned['split'].to_numpy()
    base['lexical_hash'] = base.code.map(lexical_hash)
    base['split_group'] = base.code.map(split_group_hash)
    if base.lexical_hash.eq(lexical_hash('')).any():
        raise ValueError('Empty/comment-only input must be excluded before deduplication')
    for column in ('lexical_hash', 'split_group'):
        if base.groupby(column).label.nunique().gt(1).any():
            raise ValueError(f'Conflicting labels in {column}; adjudicate instead of majority voting')
    priority = {'train': 0, 'test': 1, 'validation': 2}
    reserved = base.groupby('split_group').old_split.agg(
        lambda values: max(values, key=priority.__getitem__))
    base['_priority'] = base.id.map(lambda value: hashlib.sha256(
        f'{seed}:{value}'.encode()).hexdigest())
    ordered = base.sort_values(['_priority', 'id'])
    representatives = ordered.drop_duplicates('lexical_hash').set_index('lexical_hash').id
    lineage = base[['id', 'source_dataset', 'label', 'code_hash', 'lexical_hash',
                    'split_group', 'old_split']].copy()
    lineage['representative_id'] = lineage.lexical_hash.map(representatives)
    lineage['new_split'] = lineage.split_group.map(reserved)
    lineage['removed'] = lineage.id.ne(lineage.representative_id)
    exclusions = lineage.loc[lineage.removed].copy()

    def memberships(group):
        found = set(group.source_dataset)
        if 'source_memberships' in group:
            for value in group.source_memberships:
                found.update(json.loads(value))
        return json.dumps(sorted(found))

    memberships_by_hash = {key: memberships(group)
                           for key, group in base.groupby('lexical_hash')}
    result = ordered.drop_duplicates('lexical_hash').drop(
        columns=['_priority', 'old_split']).sort_values(['source_dataset', 'id']).reset_index(drop=True)
    result['source_memberships'] = result.lexical_hash.map(memberships_by_hash)
    corrected = make_splits(result, *held_out, seed=seed)
    corrected['split'] = corrected.split_group.map(reserved)
    return result, corrected, exclusions, lineage
