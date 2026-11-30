# Experiment outputs — model-input-v3

## C and D output index

| Path under results/ | Contents / key finding |
|---|---|
| `C_codebert.csv`, `C_comparison.csv` | CodeBERT and lexical comparison; CodeBERT test macro-F1 0.9982, accuracy 99.84% |
| `C_seqlen.csv`, `C_truncation.csv` | 256/512-token comparison and truncation rates |
| `C_shortcut.csv`, `C_per_source.csv`, `C_disagreements.md` | Identifier neutralization, per-source scores and disagreement cases |
| `C_runs/` | Training logs, environment records and saved predictions |
| `D_verifier.csv` | Single-reference pilot: rule label agreement 4/20, rule evidence hits 11/20, TF-IDF top-three evidence hits 16/20 |
| `D_grounding.csv` | Overall and source-level Evidence-item presence: 4,425/6,630 = 66.74% overall |

D's four-person annotation files and instructions are under
[`docs/member_d/`](../docs/member_d/README.md). Team agreement and reconciled-reference
scores are the next deliverables; their planned output paths are listed there.

## B outputs

The final test has 1,263 samples. Both baselines use C=10/L2/no class weighting,
threshold 0.5 and train-only fitting; character was selected on validation.

| Model | Accuracy | Macro-F1 | AUROC | FP / FN |
|---|---:|---:|---:|---:|
| Token 1-2 TF-IDF + LR | 0.994458 | 0.993601 | 0.999849 | 3 / 4 |
| Character 3-5 TF-IDF + LR | 0.998416 | 0.998173 | 0.999971 | 0 / 2 |
| Neutralized character | 0.998416 | 0.998173 | 0.999991 | 0 / 2 |

## Core deliverables

| Path under results/ | Contents / key finding |
|---|---|
| `B_baselines.csv` | Two baseline test rows with all required metrics |
| `B_sensitivity.csv`, `.png` | 24 grouped five-fold settings; C=10/L2/None wins for both families |
| `B_per_source.csv` | Primary model accuracy for all seven sources; MalwareBazzar 175/176, xLangKode 112/113, other sources all correct |
| `B_shortcut.csv` | Validation macro-F1 delta -0.000908; test delta 0.000000 after identifier replacement |
| `B_coefficients.csv` | Primary top 20/class, categories and training contexts; 13/20 positive features are decompiler-associated |
| `B_coefficients_token.csv`, `_neutralized.csv` | Supplementary 40-feature tables; neutralized model retains placeholder cues |
| `B_error_examples.csv` | Five distinct explained test errors: two character FNs plus three token errors |
| `B_error_review_notes.json` | Reviewed one-line reasons consumed by the analysis exporter |
| `B_confusion_matrix.png` | Primary test matrix: TN=400, FP=0, FN=2, TP=861 |
| `B_experiment_lock.json` | Data/source/model hashes and selection rule fixed before test |
| `B_test_ledger.json` | Exactly one final test pass for each of the three locked models |
| `B_experiment_checks.json` | Latest local B1-B5 acceptance audit of saved predictions |
| `B_code_cleanup.json` | Source-refactoring verification; final measurements remain unchanged |

## Supporting directories

| Directory | Role |
|---|---|
| `B_pilot_validation/` | Pilot smoke run; 382 training and 54 validation IDs |
| `B_tune_validation/` | Full CV results, chosen settings and per-row CV fold manifest |
| `B_baselines_validation/` | Validation model comparison and shortcut selection evidence |
| `B_pretest/` | Reproduced validation outputs immediately before model freeze |
| `B_final_test/` | All three models' saved test predictions, metrics and raw diagnostics |
| `data_v3/` | Corrected data profiles, duplicate mappings and data checks |

Raw diagnostic CSVs retain blank review columns; the reviewed root files above
are the analysis deliverables. Root `A_*` files and `history/member-a-core-v2/`
describe v2 and must not be mixed with current inputs. The code snapshot in
`history/B_final_source/` preserves the exact source used for these measurements.

Run `python scripts/check_b_experiments.py` from the repository root to audit
saved outputs and local ignored models; no fitting or test inference occurs.
Code/API guidance is in [B_WORK.md](../docs/B_WORK.md), interpretation in
[B_ANALYSIS.md](../docs/B_ANALYSIS.md). Scores concern SBAN source-cohort labels;
source/style confounding remains. The completed B6 report integration is indexed in report/README.md.

## Verification review

The [D output index](../docs/member_d/README.md) links agreement, the 20 reviewed predictions, positional/positive-similarity diagnostics, the 24-record explanation review, ten extraction checks and the original pilot.
