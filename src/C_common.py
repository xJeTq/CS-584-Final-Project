"""Member C shared helpers: v3 partitions, model-input views, metrics, test ledger.

Deliberately imports no torch/transformers so CI (requirements.txt) can test it.
Reuses the team contracts instead of re-implementing them:
  * metrics      -> src.eval.evaluate_binary            (same numbers as B)
  * preprocessing-> src.normalize.normalize_code         (same input view as B)
  * neutralizing -> src.normalize.normalize_neutralized  (B's lexer-aware regex)
"""
from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.eval import evaluate_binary
from src.normalize import normalize_code, normalize_neutralized

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
SAMPLE = ROOT/'data/sample.parquet'
PILOT = ROOT/'data/pilot.parquet'
MANIFEST = ROOT/'data/split_manifest.csv'
DATA_VERSION = ROOT/'data/DATA_VERSION.json'
RESULTS = ROOT/'results'
RUNS = RESULTS/'C_runs'                 # small logs/predictions (committed)
MODELS = ROOT/'artifacts/C_models'      # checkpoints (git-ignored, never committed)
RESULTS_CSV = RESULTS/'C_codebert.csv'
LEDGER = RESULTS/'C_test_ledger.json'
PARTITIONS = ('train', 'validation', 'test')
VIEWS = ('normalized', 'neutralized', 'raw')


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_data_version() -> dict:
    """Refuse to run on a manifest that does not match data/DATA_VERSION.json."""
    version = json.loads(DATA_VERSION.read_text())
    actual = sha256(MANIFEST)
    if actual != version['manifest_sha256']:
        raise ValueError(f'split_manifest.csv sha256 {actual} != DATA_VERSION '
                         f"{version['manifest_sha256']}; pull the matching data version")
    return version


def load_partitions(data_path=SAMPLE) -> dict[str, pd.DataFrame]:
    """Join sample (or pilot) to the frozen manifest; return train/validation/test frames."""
    check_data_version()
    frame = pd.read_parquet(data_path, columns=['id', 'source_dataset', 'code', 'label'])
    manifest = pd.read_csv(MANIFEST, usecols=['id', 'label', 'split'])
    merged = frame.merge(manifest, on='id', how='inner', suffixes=('', '_manifest'),
                         validate='one_to_one')
    if len(merged) != len(frame):
        raise ValueError(f'{len(frame) - len(merged)} rows of {data_path} are not in the manifest')
    if (merged['label'] != merged['label_manifest']).any():
        raise ValueError('label disagreement between data file and manifest')
    if merged['code'].isna().any() or (merged['code'].str.strip() == '').any():
        raise ValueError('empty code rows present; A3 should have removed them')
    merged['label'] = merged['label'].astype(int)
    return {name: merged[merged['split'] == name].drop(columns=['label_manifest', 'split'])
            .reset_index(drop=True) for name in PARTITIONS}


def model_input(code: str, view: str) -> str:
    """'normalized' = B's comment-free view (default); 'neutralized' = B4 input; 'raw' = original."""
    if view == 'normalized':
        return normalize_code(code)
    if view == 'neutralized':
        return normalize_neutralized(code)
    if view == 'raw':
        return code
    raise ValueError(f'unknown view {view!r}; choose from {VIEWS}')


def stratified_subsample(frame: pd.DataFrame, n: int | None, seed: int = SEED) -> pd.DataFrame:
    """At most n rows, stratified by (source_dataset, label) so every source keeps its share."""
    if n is None or len(frame) <= n:
        return frame.reset_index(drop=True)
    strata = frame['source_dataset'] + '|' + frame['label'].astype(str)
    if strata.value_counts().min() < 2:
        strata = frame['label']
    subset, _ = train_test_split(frame, train_size=n, random_state=seed, stratify=strata)
    return subset.sort_values('id').reset_index(drop=True)


def flat_metrics(y_true, y_pred, y_score) -> dict:
    """evaluate_binary plus tn/fp/fn/tp columns (confusion rows = truth, columns = prediction)."""
    result = evaluate_binary(np.asarray(y_true, dtype=int), np.asarray(y_pred, dtype=int),
                             np.asarray(y_score, dtype=float))
    (tn, fp), (fn, tp) = result.pop('confusion_matrix')
    result.update(tn=tn, fp=fp, fn=fn, tp=tp)
    return result


def reserve_test(run: str, view: str, ledger_path=LEDGER) -> None:
    """One test evaluation per (run, input view), mirroring B's ledger. Refuses repeats."""
    ledger_path = Path(ledger_path)
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {'evaluations': {}}
    key = f'{run}|{view}'
    if key in ledger['evaluations']:
        raise FileExistsError(f'test already evaluated for {key}; do not re-score test')
    ledger['evaluations'][key] = {'manifest_sha256': sha256(MANIFEST)}
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger, indent=2) + '\n')


def append_results(rows: list[dict], path=RESULTS_CSV) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame(rows)
    if path.exists():
        new = pd.concat([pd.read_csv(path), new], ignore_index=True)
    new.to_csv(path, index=False)
    print(f'[results] +{len(rows)} row(s) -> {path.relative_to(ROOT)}')


def env_info() -> dict:
    info = {'python': platform.python_version(), 'platform': platform.platform(), 'seed': SEED,
            'data_version': json.loads(DATA_VERSION.read_text())['version'],
            'manifest_sha256': sha256(MANIFEST)}
    for module in ('torch', 'transformers', 'datasets', 'accelerate', 'sklearn', 'pandas', 'numpy'):
        try:
            info[module] = __import__(module).__version__
        except ImportError:
            info[module] = None
    try:
        import torch
        info['cuda'] = torch.version.cuda
        info['gpu'] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none (CPU)'
    except ImportError:
        info['gpu'] = 'torch not installed'
    return info


def write_json(path, value) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, default=str) + '\n')
