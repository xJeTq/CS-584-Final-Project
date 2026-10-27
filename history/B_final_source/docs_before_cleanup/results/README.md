Use <member>_<experiment>.csv; include seed, split ID, settings, and run date. Never report fixture outputs as SBAN results.

Current B final deliverables (model-input-v3):

- B_baselines.csv: two fixed baseline test results, full metrics.
- B_sensitivity.csv / .png: 24 grouped five-fold settings and optional visualization.
- B_per_source.csv: primary model's test accuracy for all seven sources.
- B_shortcut.csv: fixed original/neutralized comparison on validation and test.
- B_coefficients.csv: primary top-20-per-class categories, notes and training contexts.
  B_coefficients_token.csv and B_coefficients_neutralized.csv are supplementary.
- B_error_examples.csv: five distinct, explained real test errors with explicit model.
- B_confusion_matrix.png: primary character model's final test matrix.
- B_experiment_lock.json / B_test_ledger.json: pre-test choices and one pass per model.
- B_experiment_checks.json: saved-prediction audit; no additional inference.

B_pretest/ and B_final_test/ contain raw diagnostic exports; their blank review
columns are superseded by the reviewed root B_coefficients*.csv and B_error_examples.csv.
B_tune_validation/ and B_baselines_validation/ are current v3 CV/validation evidence.
data_v3/ contains corrected data profiles and pre-test data validation snapshots.
Root A_* files and history/member-a-core-v2/ describe earlier v2 artifacts;
do not mix their statistics or old B scores with current inputs/results.
