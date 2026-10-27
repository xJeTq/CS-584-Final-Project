# B experimental acceptance checklist — October 26, 2026

Scope: B1-B5 experimental acceptance; B6 report/bibliography is now integrated and
independently checked in report/B6_validation.json. This checklist describes local artifacts;
it does not claim remote delivery or another person's review/receipt.

| Requirement | Local status | Evidence |
|---|---|---|
| B1 comment/whitespace normalization preserves APIs, strings and numbers | PASS | src/normalize.py; literal/comment regression tests |
| B1 token 1-2 TF-IDF and LR pilot | PASS | src/features.py; results/B_pilot_validation/B_pilot.csv; 382 train/54 validation; no pilot test scoring |
| B1 complete shared metric API | PASS | src/eval.py; accuracy, macro-F1, per-class PR/F1, AUROC, confusion matrix; tests |
| B2 two baselines on fixed shared partitions | PASS | results/B_experiment_lock.json; v3 data/manifest hashes; token 1-2 and char 3-5 |
| B2 training-only fit, CV/validation-only selection | PASS | CV fitted Pipeline; B_cv_manifest.csv; pre-test family/config lock; no train+validation refit |
| B2 one test evaluation per final configuration | PASS | results/B_test_ledger.json; each of token, char and char_neutralized has count=1 |
| B2 required final results file | PASS | results/B_baselines.csv: two baseline test rows with every required metric |
| B3 five-fold C={0.1,1,10}, L1/L2, None/balanced | PASS | results/B_sensitivity.csv: 24 configurations/120 fits, all five scores; group separation verified |
| B3 sensitivity table and optional plot | PASS | results/B_sensitivity.csv and B_sensitivity.png; mean +/- fold SD |
| B4 per-source accuracy for best validation-selected model | PASS | results/B_per_source.csv; all seven sources; no test-based family reselection |
| B4 shared decompiler-name replacement | PASS | src/normalize.py; boundary/literal tests; prepared C API note |
| B4 retrain fixed best configuration on neutralized code | PASS | frozen char_neutralized model; results/B_shortcut.csv covers validation/test |
| B4 3-4-sentence interpretation | PASS | four-sentence shortcut section in docs/B_ANALYSIS.md; placeholder/source limitations stated |
| B5 top 20 coefficients per class with categories | PASS | results/B_coefficients.csv: 40 annotated primary features; token/neutralized supplementary tables; training contexts |
| B5 five real FP/FN examples with one-line reasons | PASS | results/B_error_examples.csv: five distinct test IDs, both error types; main model has two errors and token supplies three |
| B5 best-model confusion matrix | PASS | results/B_confusion_matrix.png; primary character model selected before test |
| Reproducibility and model-input leakage checks | PASS | current data audit; frozen input/source/model hashes; current main/neutralized split groups and CV stay isolated |
| B6 report and bibliography | Integrated | report/README.md maps the updated sections; report/B6_validation.json records compilation and preserved C content |

Run `python scripts/check_b_experiments.py` to audit saved predictions, metrics,
lineage, CV, categories, contexts, error cases, one-pass ledger and required files.
It writes results/B_experiment_checks.json and never fits or invokes test prediction.
Unit/integration tests are run separately with `python -m pytest -q`.

After code cleanup, shared helpers are in src/experiment_io.py and src/diagnostics.py;
the code/command map is docs/B_WORK.md and the output/result index is results/README.md.
The exact evaluated Python source remains in history/B_final_source/. The original
lock/ledger and all final output/model hashes are preserved; acceptance verifies
old source against that indexed snapshot while still checking data/models strictly.
Refactoring evidence and current test counts are in results/B_code_cleanup.json.

## Outside local experiment completion

- Actual sharing with C/A is not claimed; docs/B_HANDOFF.md is prepared for the user.
- Remote push/PR and formal team sign-off remain separate from local completion.
- Independent annotation of D's gold claims and proofreading are shared future work.
- B6 report/references were subsequently completed under the user's instruction; see report/main.pdf.
- Combined token+character features and a source-held-out model run are optional
  stretch items. The held-out data manifest exists, but no such model score is claimed.

The original full-section completion condition also includes publishing artifacts;
remote delivery remains separate from these local experimental/report checks.
Cohort-label noise and source/style/semantic-clone limits
remain and are discussed in B_ANALYSIS.md.
