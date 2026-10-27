# Member B: current implementation and experiments

Member B is Haowei Yuan. Work is local on `member-b/lexical-baselines` based on
A's `data-pipeline` commit `1ac3d0e`; no commit or push has been made by this work.

## Active data

Use `data/DATA_VERSION.json` first. The active data are **model-input-v3**:
12,506 rows, 3,997 benign-source and 8,509 malware-source targets. Main counts
are 9,964 train / 1,279 validation / 1,263 test. Pilot has 490 rows (70/source):
382 train / 54 validation / 54 test; only its train/validation rows are used.

A documented its whitespace-only deduplication and the remaining comment-varying
risk. The user authorized a correction: 606 additional comment-free token
redundancies were removed, and neutralized-identifier groups now remain together
in main/source-held-out partitions and CV. Original validation groups are never
moved to test. See `docs/DATA_CHANGELOG.md` for every decision and limitation.
Current summaries are `results/data_v3/` and `data/V3_*.csv`.

## Implementation and shared API

- `src/normalize.py`: comment removal and external whitespace normalization,
  preserving API case, strings/raw strings, character literals and numbers.
  `neutralize_decompiler_names(code)` replaces standalone sub_<hex>, v<digits>,
  and LODWORD; literal and comment contents are preserved. This is a lexical
  preprocessor, not a full C/C++ compiler or semantic analyzer.
- `src/features.py`: token 1-2 gram or character 3-5 gram TF-IDF, min_df=2,
  max_features=100000, case preserved, sublinear TF, smooth IDF, L2 norm.
  Logistic regression: liblinear, max_iter=2000, seed=42, threshold=0.5.
- `src/eval.py`: `evaluate_binary(y_true, y_pred, y_score=None)` returns accuracy,
  macro-F1, per-class precision/recall/F1/support, AUROC and confusion matrix.
  Labels/order are BENIGN=0, MALICIOUS=1. Scores must be one class-1 probability
  or decision score per row. AUROC is null for a single-class subset or no scores.
- `src/train_baselines.py`: joins/validates the current manifest, checks model-input
  group isolation, runs pilot, tuning and validation diagnostics, and records data,
  source-code hashes and versions. Convergence warnings fail experiments.
- Five-fold tuning uses **StratifiedGroupKFold on split_group** for C in
  {0.1,1,10}, L1/L2, and class_weight None/balanced. Each fold fits its own TF-IDF
  vocabulary/IDF. Fitted fold vectorizers are temporarily cached across LR settings;
  no cache crosses folds or survives the run. `B_cv_manifest.csv` records folds.

## Reproduce

Run from the repository root:

```bash
source .venv/bin/activate
python -m pytest -q
python scripts/validate_data.py
python -m src.train_baselines --stage pilot
python -m src.train_baselines --stage tune
python -m src.train_baselines --stage baselines \
  --selection results/B_tune_validation/B_selection.json
```

Result directories cannot be overwritten; use a fresh `--output` for a repeat.
A completed run already has its output directory. Current result paths are
`results/B_pilot_validation/`, `results/B_tune_validation/` and
`results/B_baselines_validation/`. To reproduce data itself without changing the
checkout, use the snapshot/destination command in `docs/DATA_CHANGELOG.md`.

## Historical results

All v2 B CV/validation artifacts are under
`history/member-a-core-v2/results/B_*/`. They are superseded and are not current
performance estimates. The old work note is retained as
`history/member-a-core-v2/B_WORK_before_repair.md`. A's original summaries and
report/PDF also remain v2 historical artifacts; report updates are deferred.
Do not mix old selections, predictions or manifests with the current Parquet.

## Final experiment status

Local B1-B5 experiments and analysis are complete. Current data/configurations,
primary family and final weights were fixed before test in
`results/B_experiment_lock.json`. This user-authorized B experiment freeze does
not claim formal team sign-off. Both baseline families use C=10/L2/no weighting,
threshold 0.5, train-only fitting; character was selected on validation.

`results/B_test_ledger.json` records one final test pass for token, character and
the prespecified neutralized character model. Do not invoke test prediction again.
Run `python scripts/check_b_experiments.py` to audit saved predictions/metrics.
The final models are stored locally under ignored `artifacts/B_models/` and are
not intended for Git publication as checkpoints.

The reviewed root coefficient files contain 40 categorized entries each, and
`results/B_error_examples.csv` explains five distinct test cases: both primary
character FNs plus three token errors. Raw diagnostic CSVs retain blank annotation
fields; the reviewed root files are the completed analysis deliverables.

See `docs/B_ANALYSIS.md` for findings, `docs/B_EXPERIMENT_CHECKLIST.md` for every
requirement and `docs/B_HANDOFF.md` for the prepared A/C interfaces and status.
Report/bibliography updates remain deferred. No Git commit/push, teammate message,
formal team meeting, independent D annotation or cross-member proofreading is claimed.

Cohort-label noise, source/style shortcuts and semantic near-clones remain possible.
The grouping and audits address the specified exact representations, not every
possible form of leakage or ground-truth error.

## Corrected v3 results

| Features | Grouped CV macro-F1 | Validation macro-F1 | Validation accuracy |
|---|---:|---:|---:|
| token | 0.994569 | 0.993647 | 0.994527 |
| char | 0.998735 | 0.998181 | 0.998436 |

Both families select C=10, L2 and no class weighting by grouped CV.
The character model has one FP and one FN. Neutralization gives validation
macro-F1 0.997274 (delta -0.000908, about -0.091 percentage points).
Base and neutralized train/validation input overlap counts are both zero.
Placeholder features and other source/style cues can still be predictive;
a small score drop does not prove behavior-based detection.

Pre-test data-validation snapshot: `results/data_v3/D_validation.json`.
Final test execution is recorded separately in `results/B_test_ledger.json`;
final artifact acceptance is `results/B_experiment_checks.json`.

## Final test results

| Model | Test macro-F1 | Test accuracy | Test AUROC | FP | FN |
|---|---:|---:|---:|---:|---:|
| Token | 0.993601 | 0.994458 | 0.999849 | 3 | 4 |
| Character (preselected primary) | 0.998173 | 0.998416 | 0.999971 | 0 | 2 |
| Neutralized character | 0.998173 | 0.998416 | 0.999991 | 0 | 2 |

The character model's identical neutralized test F1 does not rule out style
shortcuts; placeholder features remain strongly predictive. All models were
fixed before test and no test-based tuning or family selection was performed.
