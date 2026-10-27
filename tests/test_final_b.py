import pandas as pd
import pytest

from scripts.analyze_b_results import training_contexts
from src import experiment_io
from src.diagnostics import select_errors
from src.experiment_io import (check_locked_inputs, reserve_model_evaluation,
                               sha256, verify_input_hashes, write_json)


def test_lock_rejects_changed_data_or_model(tmp_path):
    data, model = tmp_path/'data', tmp_path/'model'
    data.write_text('frozen dataset')
    model.write_text('frozen weights')
    lock = dict(input_sha256={str(data): sha256(data)},
                models={'token': dict(path=str(model), sha256=sha256(model))})
    check_locked_inputs(lock)
    model.write_text('changed weights')
    with pytest.raises(ValueError, match='Locked model changed'):
        check_locked_inputs(lock)
    model.write_text('frozen weights')
    data.write_text('changed dataset')
    with pytest.raises(ValueError, match='Locked experiment input changed'):
        check_locked_inputs(lock)


def test_test_reservation_and_lock_cannot_be_overwritten(tmp_path):
    ledger = dict(models={})
    reserve_model_evaluation(ledger, 'token')
    with pytest.raises(FileExistsError):
        reserve_model_evaluation(ledger, 'token')
    assert ledger['models']['token']['metric_evaluations'] == 0
    path = tmp_path/'lock.json'
    write_json(path, {'threshold': .5}, exclusive=True)
    with pytest.raises(FileExistsError):
        write_json(path, {'threshold': .4}, exclusive=True)


def test_coefficient_context_requires_an_actual_token_feature():
    training = pd.DataFrame([dict(id='substring', source_dataset='a', code='int data;'),
                             dict(id='actual', source_dataset='a', code='int a = 0;')])
    examples = training_contexts(training, 'token', 'a', False, 'generic token')
    assert [item['id'] for item in examples] == ['actual']


@pytest.mark.parametrize('suffix', ['.py', '.json'])
def test_historical_snapshot_only_verifies_original_python_sources(tmp_path, monkeypatch, suffix):
    live, archived = tmp_path/f'live{suffix}', tmp_path/f'old{suffix}'
    live.write_text('original')
    archived.write_text('original')
    expected = {str(live): sha256(live)}
    lock, snapshot = tmp_path/'lock.json', tmp_path/'snapshot.json'
    write_json(lock, {'frozen': True})
    write_json(snapshot, dict(experiment_lock_sha256=sha256(lock), files={str(live):
                             dict(path=str(archived), sha256=sha256(archived), locked=True,
                                  refactored=True)}))
    monkeypatch.setattr(experiment_io, 'LOCK', lock)
    live.write_text('refactored')
    with pytest.raises(ValueError):
        verify_input_hashes(expected)  # New training always requires current code.
    if suffix == '.json':
        with pytest.raises(ValueError):
            verify_input_hashes(expected, source_snapshot=snapshot)
    else:
        assert verify_input_hashes(expected, source_snapshot=snapshot) == [str(live)]
        index = experiment_io.read_json(snapshot)
        index['files'][str(live)]['refactored'] = False
        write_json(snapshot, index)
        with pytest.raises(ValueError):
            verify_input_hashes(expected, source_snapshot=snapshot)
        index['files'][str(live)]['refactored'] = True
        write_json(snapshot, index)
        archived.write_text('corrupted')
        with pytest.raises(ValueError):
            verify_input_hashes(expected, source_snapshot=snapshot)


def test_shared_error_sampler_excludes_prior_cases_and_keeps_both_error_types():
    data = pd.DataFrame(dict(id=['seen', 'fp', 'fn', 'correct'], label=[1, 0, 1, 0],
                             prediction=[0, 1, 0, 0], probability_malicious=[.01, .8, .3, .1]))
    chosen = select_errors(data, limit=5, exclude_ids={'seen'})
    assert chosen.id.tolist() == ['fp', 'fn']
    assert set(chosen.error_type) == {'false_positive', 'false_negative'}
