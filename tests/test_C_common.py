"""Member C helpers: frozen partitions, input views, subsampling, metrics, one-pass test ledger.

Runs in CI with requirements.txt only (no torch/transformers).
"""
import pytest

from src.C_common import (PILOT, flat_metrics, load_partitions, model_input, reserve_test,
                          stratified_subsample)


def test_partitions_match_frozen_v3_counts():
    parts = load_partitions()
    assert {k: len(v) for k, v in parts.items()} == {'train': 9964, 'validation': 1279, 'test': 1263}
    ids = [set(v['id']) for v in parts.values()]
    assert not (ids[0] & ids[1] or ids[0] & ids[2] or ids[1] & ids[2])


def test_pilot_uses_same_manifest_partitions():
    parts = load_partitions(PILOT)
    assert {k: len(v) for k, v in parts.items()} == {'train': 382, 'validation': 54, 'test': 54}


def test_subsample_is_deterministic_and_keeps_every_source():
    train = load_partitions()['train']
    a, b = stratified_subsample(train, 5000), stratified_subsample(train, 5000)
    assert len(a) == 5000 and a['id'].tolist() == b['id'].tolist()
    assert set(a['source_dataset']) == set(train['source_dataset'])
    assert abs(a['label'].mean() - train['label'].mean()) < 0.01


def test_views_reuse_b_preprocessing():
    code = 'int sub_4A1(int v3) { // note\n return LODWORD(v3); }'
    assert '// note' not in model_input(code, 'normalized')
    assert model_input(code, 'neutralized') == \
        'int DECOMP_FUNCTION(int DECOMP_VARIABLE) { return DECOMP_MACRO(DECOMP_VARIABLE); }'
    assert model_input(code, 'raw') == code
    with pytest.raises(ValueError):
        model_input(code, 'other')


def test_flat_metrics_uses_shared_contract():
    m = flat_metrics([0, 1, 1, 0], [0, 1, 0, 0], [0.1, 0.9, 0.4, 0.2])
    assert (m['tn'], m['fp'], m['fn'], m['tp']) == (2, 0, 1, 1)
    assert m['auroc'] == 1.0 and m['malicious_recall'] == 0.5


def test_test_ledger_refuses_second_evaluation(tmp_path):
    ledger = tmp_path/'ledger.json'
    reserve_test('C_main_L512', 'normalized', ledger)
    reserve_test('C_main_L512', 'neutralized', ledger)
    with pytest.raises(FileExistsError):
        reserve_test('C_main_L512', 'normalized', ledger)
