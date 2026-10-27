import json

import pandas as pd
import pytest

from src.load_sban import lexical_hash, make_splits, normalized_hash
from src.prepare_splits import correct_partitions, split_group_hash
from src.train_baselines import training_folds


def fixture_data():
    rows = [dict(id=f'{source}-{i}', source_dataset=source, label=label,
                 label_name='BENIGN' if label == 0 else 'MALICIOUS',
                 code=f'int f_{source}_{i}(){{ return {i}; }}',
                 source_memberships=json.dumps([source]))
            for source, label in [('ba', 0), ('bb', 0), ('ma', 1), ('mb', 1)]
            for i in range(60)]
    rows.extend([
        dict(rows[0], id='comment-variant', source_dataset='bb',
             source_memberships='["bb"]', code='/* comment */ '+rows[0]['code']),
        dict(rows[120], id='renamed-one', code='int sub_a1(){ return 101; }'),
        dict(rows[120], id='renamed-two', code='int sub_a2(){ return 101; }')])
    data = pd.DataFrame(rows)
    data['code_hash'] = data.code.map(normalized_hash)
    data['lexical_hash'] = data.code.map(lexical_hash)
    manifest = make_splits(data, 'bb', 'mb')
    for identifier, split in [('ba-0', 'train'), ('comment-variant', 'validation'),
                              ('renamed-one', 'train'), ('renamed-two', 'test')]:
        manifest.loc[manifest.id == identifier, 'split'] = split
    return data, manifest


def test_dedup_reserves_observed_validation_and_groups_renamed_code():
    data, old = fixture_data()
    current, manifest, removed, lineage = correct_partitions(data, old, held_out=('bb', 'mb'))
    assert len(removed) == 1 and len(current) == len(data)-1
    assert current.lexical_hash.is_unique
    group = lexical_hash(data.loc[data.id == 'ba-0', 'code'].iloc[0])
    representative = current.loc[current.lexical_hash == group].iloc[0]
    assert json.loads(representative.source_memberships) == ['ba', 'bb']
    mapping = manifest.set_index('id')
    assert mapping.loc[representative.id, 'split'] == 'validation'
    assert mapping.loc[representative.id, 'held_out_split'] == 'test'
    assert mapping.loc['renamed-one', 'split'] == mapping.loc['renamed-two', 'split'] == 'test'
    for column in ['split', 'held_out_split']:
        assert manifest.groupby('split_group')[column].nunique().max() == 1
    assert not ((lineage.old_split == 'validation') & (lineage.new_split == 'test')).any()
    assert current.code.tolist() == data.set_index('id').loc[current.id, 'code'].tolist()


def test_repair_is_order_independent_and_preserves_literal_differences():
    assert lexical_hash('puts("a  b");') != lexical_hash('puts("a b");')
    assert split_group_hash('puts("sub_a1");') != split_group_hash('puts("sub_a2");')
    data, manifest = fixture_data()
    first = correct_partitions(data, manifest, held_out=('bb', 'mb'))
    second = correct_partitions(data.sample(frac=1, random_state=13),
                                manifest.sample(frac=1, random_state=7), held_out=('bb', 'mb'))
    pd.testing.assert_frame_equal(first[0], second[0])
    pd.testing.assert_frame_equal(first[1], second[1])


def test_conflicting_targets_are_rejected_before_selection():
    data, manifest = fixture_data()
    data.loc[data.id == 'comment-variant', 'label'] = 1
    manifest.loc[manifest.id == 'comment-variant', 'label'] = 1
    with pytest.raises(ValueError, match='Conflicting labels'):
        correct_partitions(data, manifest, held_out=('bb', 'mb'))


def test_cross_validation_keeps_all_equivalent_inputs_together():
    rows = [dict(id=f'{label}-{group}-{variant}', label=label,
                 code=f'code {label} {group} {variant}', lexical_hash=f'lex-{label}-{group}-{variant}',
                 split_group=f'{label}-{group}')
            for label in [0, 1] for group in range(20) for variant in range(2)]
    data = pd.DataFrame(rows)
    folds = training_folds(data)
    all_heldout = []
    for train, validation in folds:
        assert not set(data.iloc[train].split_group) & set(data.iloc[validation].split_group)
        assert set(data.iloc[train].label) == set(data.iloc[validation].label) == {0, 1}
        all_heldout.extend(validation.tolist())
    assert sorted(all_heldout) == list(range(len(data)))
