"""Shared experiment paths, JSON writes and frozen-artifact verification.

Final measurements keep their original lock. After code-only cleanup, old Python
sources are verified against the explicitly indexed snapshot, never substituted
for changed data, configuration, predictions or model weights.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = Path('results/B_experiment_lock.json')
LEDGER = Path('results/B_test_ledger.json')
PRETEST = Path('results/B_pretest')
FINAL = Path('results/B_final_test')
MODELS = Path('artifacts/B_models')
SOURCE_SNAPSHOT = ROOT/'history/B_final_source/SNAPSHOT.json'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def write_json(path, value, exclusive=False):
    path = Path(path)
    text = json.dumps(value, indent=2)+'\n'
    if exclusive:
        with path.open('x') as stream:
            stream.write(text)
    else:
        temporary = path.with_suffix('.tmp')
        temporary.write_text(text)
        temporary.replace(path)


def verify_input_hashes(expected, *, source_snapshot=None):
    """Strict by default; audits may supply the recorded evaluated-source index."""
    snapshot = read_json(source_snapshot) if source_snapshot and Path(source_snapshot).exists() else {}
    archived = []
    for name, checksum in expected.items():
        path = Path(name)
        if path.is_file() and sha256(path) == checksum:
            continue
        entry = snapshot.get('files', {}).get(name, {})
        if (path.suffix == '.py' and entry.get('locked') and entry.get('refactored')
                and entry.get('sha256') == checksum
                and LOCK.exists() and snapshot.get('experiment_lock_sha256') == sha256(LOCK)):
            original = ROOT/entry['path']
            if original.is_file() and sha256(original) == checksum:
                archived.append(name)
                continue
        raise ValueError(f'Locked experiment input changed: {name}')
    return archived


def check_locked_inputs(lock):
    archived = verify_input_hashes(lock['input_sha256'], source_snapshot=SOURCE_SNAPSHOT)
    for name, item in lock['models'].items():
        if sha256(item['path']) != item['sha256']:
            raise ValueError(f'Locked model changed: {name}')
    return archived


def reserve_model_evaluation(ledger, name):
    """Reserve one pass; even an interrupted pass is not silently repeated."""
    if name in ledger['models']:
        raise FileExistsError(f'Test evaluation already reserved: {name}')
    ledger['models'][name] = dict(status='started', metric_evaluations=0)
