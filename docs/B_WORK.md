# B code and experiment guide

B1-B5 local experiments and analysis are complete. Final numbers and artifact
locations are maintained in [../results/README.md](../results/README.md); their
interpretation is in [B_ANALYSIS.md](B_ANALYSIS.md). B6 is integrated in report/main.pdf; see report/README.md for its section/build map.

## Core structure and responsibilities

```text
data/sample.parquet + split_manifest.csv
  -> normalize.py -> features.py -> train_baselines.py (grouped CV / validation)
  -> finalize_b_experiments.py (lock models -> one final test pass)
  -> analyze_b_results.py (reviewed coefficients / error cases)
  -> check_b_experiments.py (audit saved outputs)
```

| File | Core functions | Responsibility / output |
|---|---|---|
| `src/normalize.py` | `normalize_code`, `neutralize_decompiler_names` | Remove comments/external whitespace; preserve APIs/literals/numbers; replace complete decompiler identifiers |
| `src/features.py` | `build_pipeline` | Construct token 1-2 or char 3-5 TF-IDF + logistic regression |
| `src/eval.py` | `evaluate_binary` | One shared binary metric contract for B and C |
| `src/prepare_splits.py` | `correct_partitions`, `split_group_hash` | Global lexical deduplication and whole-group partition reservation |
| `src/train_baselines.py` | `load_partitions`, `training_folds`, `tune`, `run` | Validate/join inputs; run pilot, five-fold grouped CV and validation; write `B_run.json` and CSVs |
| `src/diagnostics.py` | `select_errors`, `flat_metrics`, `export_diagnostics` | Shared FP/FN sampling and raw prediction/source/coefficient/matrix exports |
| `src/experiment_io.py` | `sha256`, `write_json`, `check_locked_inputs` | Shared paths, immutable/atomic JSON and frozen source/data/model verification |
| `scripts/finalize_b_experiments.py` | `prepare`, `final_test` | Reproduce validation, freeze train-only models, then score each final configuration once |
| `scripts/analyze_b_results.py` | `annotate_coefficients`, `annotate_errors` | Add categories/training contexts and reviewed explanations to final analysis CSVs |
| `scripts/check_b_experiments.py` | `check_predictions`, `check_cv`, `check_coefficients`, etc. | Separate acceptance checks; write `B_experiment_checks.json` without inference |
| `scripts/fix_duplicate_leakage.py` / `validate_data.py` | CLI | Reproduce/check v3 data; details in DATA_CHANGELOG.md |

Human-readable error explanations are input data in
`results/B_error_review_notes.json`, not embedded in the model/analysis code.
Raw review sheets in B_pretest/B_final_test are retained; the reviewed root
`B_coefficients*.csv` and `B_error_examples.csv` are the completed deliverables.

## Fixed protocol

- Version model-input-v3: 12,506 rows; 9,964 train / 1,279 validation / 1,263 test.
  Pilot has 490 rows: 382 train / 54 validation / 54 unused test IDs.
- TF-IDF: case preserved, min_df=2, max_features=100000, sublinear TF, smooth IDF,
  L2-normalized vectors. LR: liblinear, max_iter=2000, seed=42.
- Five-fold StratifiedGroupKFold uses `split_group`. Each fold fits its own
  vocabulary/IDF; temporary vectorizer caches never cross folds.
- Grid: C={0.1,1,10}, L1/L2, class_weight None/balanced = 24 configurations.
  CV selects C=10/L2/None for both families; validation selects character as primary.
- Threshold 0.5; final training uses train only. Original/neutralized models and
  selection rules were locked before final test. Test is already complete.
- FP/FN are measured against source-cohort labels. Source/style confounding and
  semantic near-clones remain limitations; negligible ablation delta is not proof
  of behavior-based detection.

## Commands

From the repository root, inspect the existing completed experiment safely:

```bash
source .venv/bin/activate
python -m pytest -q
python scripts/validate_data.py
python scripts/check_b_experiments.py
```

For a **fresh experiment** with fresh output paths, the lifecycle is:

| Stage | Entry point | Output |
|---|---|---|
| Pilot | `python -m src.train_baselines --stage pilot` | `results/B_pilot_validation/` |
| CV | `python -m src.train_baselines --stage tune` | `results/B_tune_validation/` |
| Validation | `python -m src.train_baselines --stage baselines --selection results/B_tune_validation/B_selection.json` | `results/B_baselines_validation/` |
| Pre-test freeze | `python scripts/finalize_b_experiments.py prepare` | lock, B_pretest/, ignored local models |
| Final test | `python scripts/finalize_b_experiments.py test` | B_final_test/ and required root CSVs |
| Analysis | `python scripts/analyze_b_results.py` | reviewed coefficient/error CSVs |

Existing run directories and the completed final-test ledger block overwrites.
Do not repeat test inference in this checkout. Analysis and acceptance may reuse
saved predictions. Full coefficient/model verification needs the ignored local
`artifacts/B_models/` files; checkpoints are not intended for Git publication.

## C's shared API

```python
from src.eval import evaluate_binary
from src.normalize import neutralize_decompiler_names

metrics = evaluate_binary(y_true, y_pred, malicious_scores)
neutralized_code = neutralize_decompiler_names(raw_code)
```

Labels/order are BENIGN=0 and MALICIOUS=1. Scores are a one-dimensional class-1
probability or decision score; confusion rows are truth, columns prediction.
AUROC is null for single-class subsets or missing scores. Per-source accuracy
is meaningful here; fixed-two-class macro-F1 includes an absent class.
The shared regex is `\b(?:(?P<function>sub_[0-9a-fA-F]+)|(?P<variable>v\d+)|(?P<macro>LODWORD))\b`;
use the lexer-aware function so strings/comments are preserved. Keep raw code
for D and use C's own checkpoint tokenizer rather than B's TF-IDF tokenizer.

## History and source cleanup

- `history/member-a-core-v2/`: original data, A audit and superseded B scores.
- `history/B_final_source/SNAPSHOT.json`: exact evaluated Python sources and
  original output/model hashes, captured before code-only refactoring.
- `results/B_code_cleanup.json`: refactoring checks and unchanged-output evidence.

The original experiment lock/ledger are not rewritten. Auditing may resolve an
old source hash for an explicitly recorded orchestration-module refactor through
its indexed snapshot. Preprocessing/features/metrics and data/config/model files
still require their original hashes. New training checks current source strictly and cannot silently reuse
a selection made with another code version. Core preprocessing, feature settings,
metric formulas, data and trained weights are unchanged by cleanup.

[Checklist](B_EXPERIMENT_CHECKLIST.md) records local acceptance; [handoff](B_HANDOFF.md)
is prepared for A/C. No teammate message, remote publication, team sign-off,
independent D annotation or proofreading is claimed.
