# CS 584: Evidence-Grounded Malware Detection

The project studies two tasks: classify source-code snippets as benign/malicious,
and verify whether natural-language security explanations are supported by code.
Member A (Anthony Curcio-Petraccoro) prepared the data; Member B (Haowei Yuan)
completed the lexical baselines, shortcut analysis and B's report/bibliography.
C/D work retains dedicated sections in the shared course report.

## Current state

- **Data:** model-input-v3, 12,506 rows; train/validation/test = 9,964/1,279/1,263.
  Read [data/DATA_VERSION.json](data/DATA_VERSION.json) before combining artifacts.
- **B result:** character TF-IDF + logistic regression reaches **99.84% test accuracy**,
  with 0 false positives and 2 false negatives among 1,263 test samples.
- **Interpretation:** source/decompiler-style features remain predictive. These
  cohort-label scores do not establish behavioral malware detection.
- **Status:** local B1-B5 experiment checks pass. No Git publication, teammate
  notification or formal team sign-off is claimed.

## Where to look

| Location | Purpose |
|---|---|
| [src/](src/) | Reusable preprocessing, features, metrics, CV and diagnostic helpers |
| [scripts/](scripts/) | Data repair, final evaluation, analysis and acceptance entry points |
| [docs/B_WORK.md](docs/B_WORK.md) | Core code structure, public APIs and run commands |
| [results/README.md](results/README.md) | Authoritative output index and final result table |
| [docs/B_ANALYSIS.md](docs/B_ANALYSIS.md) | Sensitivity, shortcut and error interpretation |
| [report/README.md](report/README.md) | B6 section map, bibliography, compiled PDF and build instructions |
| [docs/B_EXPERIMENT_CHECKLIST.md](docs/B_EXPERIMENT_CHECKLIST.md) | Requirement-by-requirement B1-B5 checklist |
| [docs/DATA_CHANGELOG.md](docs/DATA_CHANGELOG.md) | 606 added duplicate exclusions and grouped-split correction |

## Install and check

The local B run used Python 3.13.13; CI uses Python 3.12. Dependencies are pinned.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
python -m pytest -q
python scripts/validate_data.py
python scripts/check_b_experiments.py
```

The last command audits saved predictions and local frozen models; it performs
no fitting or test inference. Full model-level auditing requires the ignored
`artifacts/B_models/` files produced locally during final preparation. Do not
commit model checkpoints. See B_WORK.md for fresh-run training commands.

## Data and experiment rules

Classifiers use code only, with BENIGN=0 and MALICIOUS=1 source-cohort targets.
Global comment-free token deduplication and grouped folds prevent the specified
base/neutralized representations from crossing partitions. Preserve original code
for D's evidence lines. The shared seed is 42; never tune on final test outcomes.

B's completed experiment is fixed by `results/B_experiment_lock.json`; its ledger
records one test pass per model. Code cleanup preserves the evaluated source in
`history/B_final_source/`, without changing the original lock, models or results.
Original A/v2 artifacts and old B scores are historical; see [data/README.md](data/README.md).
Archive-ingestion records remain in [data/inventory.md](data/inventory.md).

Use member branches and reviewed PRs; do not force-push shared branches. Record
actual contributions in CONTRIBUTIONS.md. All-member D annotation, proofreading
and report integration remain team tasks. Never execute dataset source code or
commit full archives, executable binaries, credentials or model checkpoints.
