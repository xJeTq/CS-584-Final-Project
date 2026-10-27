# Member B: implementation and current experiments

Work is based on A's `data-pipeline` commit `1ac3d0e`; the local working branch is
`member-b/lexical-baselines`. Nothing has been committed or pushed by this work.
Haowei Yuan is Member B, as confirmed in this chat.

## A handoff review

The checked-in artifacts pass `scripts/validate_data.py` locally. There are 13,112
unique whitespace-normalized code hashes: 3,997 benign-source targets and 9,115
malware-source targets. The main split contains 10,489 training, 1,311 validation,
and 1,312 test rows. The pilot contains 490 rows (70/source), including 394 training,
43 validation, and 53 test IDs. `origin/main` at the time of inspection contains
only README; A's implementation and artifacts are on `data-pipeline`.

A1-A5 technical artifacts and A's report sections are available. Team schema review,
split freeze, colleague handoff, final B/C/D report integration and proofreading
are not recorded as complete. The full source archive's `/workspace/datasets/`
location is from A's environment; the archive is not present in this Mac checkout
and is unnecessary for these checked-in Parquet experiments.

Important interpretation limits:

- Labels are source-cohort targets, not manually verified snippet-level truth.
- BODMAS/Sorel20m evidence has no accepted exact-code joins; mismatched evidence
  remains quarantined. This does not block code-only classification.
- A deduplicates whitespace-normalized code with comments retained. B's removal
  of comments can introduce additional equivalent inputs across partitions.
- Dataset source and code style can predict targets. High random-split scores
  alone do not establish detection of malicious behavior.

## B1 implementation

- `src/normalize.py`: C/C++ lexical comment removal and whitespace normalization;
  keep API case, strings (including internal whitespace), raw strings and numbers.
  Shared decompiler neutralization replaces standalone `sub_<hex>`, `v<digits>`,
  and `LODWORD`, preserving literal/comment contents. It is a lightweight lexer,
  not a full C/C++ parser.
- `src/features.py`: token 1-2 gram or character 3-5 gram TF-IDF, `min_df=2`,
  at most 100,000 features, case preserved, sublinear TF, smooth IDF and L2 norm.
  LR uses liblinear (supports L1 and L2), seed 42, 2,000-iteration ceiling.
- `src/eval.py`: `evaluate_binary(y_true, y_pred, y_score=None)` returns JSON-safe
  accuracy, macro-F1, each class's precision/recall/F1/support, class-1 AUROC,
  and a confusion matrix in fixed `[BENIGN, MALICIOUS]` order. `y_score` is a
  one-dimensional malicious-class probability or decision score. AUROC is null
  for a single-class subset or absent scores. Threshold is 0.5 in the LR runner.
- `src/train_baselines.py`: validates the sample/manifest join, honors existing
  partitions, records code/data hashes and runtime versions, runs pilot, CV,
  baselines and validation shortcut diagnostics. Convergence warnings fail runs.

## Reproduce

Use the repository root and the local environment:

```bash
source .venv/bin/activate
python -m pytest -q
python scripts/validate_data.py
python -m src.train_baselines --stage pilot
python -m src.train_baselines --stage tune
python -m src.train_baselines --stage baselines \
  --selection results/B_tune_validation/B_selection.json
```

Run directories cannot be overwritten. For a deliberate repeat, specify a new
`--output results/B_<run_name>`. The pilot honors the real manifest and uses only
its 394 training/43 validation rows; its 53 test IDs are excluded from the run.
CV fits a fresh TF-IDF/LR Pipeline inside each of five stratified training folds,
for C in {0.1, 1, 10}, L1/L2 and class_weight None/balanced. No full-training
vocabulary or IDF is shared across folds. Each feature family's configuration is
chosen by mean CV macro-F1, then assessed on validation. The best validation
family receives the fixed-configuration neutralization/retraining check.

Outputs are under `results/B_pilot_validation/`, `results/B_tune_validation/`, and
`results/B_baselines_validation/`. Each run has `B_run.json`; the baseline run also
has metrics, per-source scores, predictions, confusion matrices, coefficient
review tables, five error examples and a shortcut summary. Empty `category`,
`review_note`, or `review_reason` cells require human review before final reporting.
Coefficient features are correlations, not security explanations.

## Preliminary findings (untuned C=1, L2)

The full-training initial run is saved separately in `results/B_initial_validation/`.
Token TF-IDF gives validation macro-F1 0.994611 and accuracy 0.995423; character
TF-IDF gives macro-F1 0.997304 and accuracy 0.997712. These are candidate-split
validation scores, not test performance. The character model makes three errors
(one false positive, two false negatives), so its error sheet has all three
available errors rather than inventing five.

The top positive character coefficients include fragments of `sub_` identifiers;
top negative features include `static`, `long` and syntax/spacing fragments.
Neutralizing the named decompiler patterns changes 5,354 training and 660
validation inputs. Validation macro-F1 stays 0.997304, but the retrained model's
largest positive coefficients include `DECOMP_*` placeholder fragments. Replacing
names preserves their presence and multiplicity, and other style markers remain.
This experiment therefore does not rule out shortcut learning or establish that
the model detects malicious behavior.

The preprocessing audit finds 489 redundant B-normalized training rows and 61
validation rows (4.65%) matching a training input after comment removal. None of
the normalized training groups has conflicting cohort labels. Restricting the
initial character predictions to the 1,250 non-overlapping validation rows gives
macro-F1 0.997244; the source/style issue remains. This diagnostic does not alter
A's manifest, repair CV duplicate groups, or justify declaring leakage solved.
Reproduce the audit using:

```bash
python scripts/audit_b_preprocessing.py \
  --predictions results/B_initial_validation/B_validation_best_predictions.csv \
  --output results/B_initial_validation/B_preprocessing_audit_repeat.json
```

The visible errors also illustrate label limitations: a Dike malware-source target
is a placeholder `main` function with only `return 0`, while an ExeBench
benign-source target is a very short `main` calling an unavailable `f`. Describing
these as cohort-label FP/FN does not establish their actual maliciousness.

## CV-selected validation results

Both feature families select C=10, L2, and no class weighting by training-only
five-fold macro-F1. All 24 configurations (120 fits) completed without a
convergence warning. The CV means/stds and all fold scores are in
`results/B_tune_validation/B_sensitivity.csv`.

| Features | Mean CV macro-F1 | CV std | Validation macro-F1 | Validation accuracy | Validation AUROC |
|---|---:|---:|---:|---:|---:|
| Token 1-2 | 0.994603 | 0.001153 | 0.993717 | 0.994661 | 0.999915 |
| Character 3-5 | 0.998876 | 0.000616 | 0.998201 | 0.998474 | 0.999926 |

These assessed settings are selected by CV; they are not a claim that C=10 gives
the best observed validation score for every family (the initial token C=1 run
scored higher on validation). Final settings and model comparisons remain for
review before touching test. `balanced` did not improve either family's best
mean CV macro-F1 within this grid. Normalization-equivalent training rows can
appear in different CV folds, so CV estimates retain that caveat.

The selected character model has one FP and one FN. Its two error cases and 40
coefficient entries are preserved for review. Decompiler-name neutralization
reduces validation macro-F1 from 0.998201 to 0.997304, a difference of -0.000898
(about -0.090 percentage points). The placeholder/style limitation above still
applies. Tuned outputs are in `results/B_baselines_validation/`; all `B_run.json`
records have `test_evaluated=false`. Local environment versions are recorded in
`results/B_environment.txt` (Python 3.13.13, scikit-learn 1.6.1).

| B item | Current status |
|---|---|
| B1 pipeline and pilot | Implemented and run; shared metric API available to C |
| B2 two baselines | Candidate-split validation done; official test results pending |
| B3 sensitivity | Full five-fold grid done; per-fold tables available |
| B4 shortcut | Per-source validation scores and neutralized retraining done; test comparison pending |
| B5 analysis | Figures/coefficient/error sheets generated; categories and error reasons need review |
| B6 report/references | Not yet integrated; checked-in report/main.pdf is still A's earlier draft |

## Remaining work

These runs use A's candidate split. They are preliminary validation results;
the 1,312 test rows have not been evaluated. After the team records the actual
freeze, confirm the manifest/code hashes, lock all settings using CV/validation,
and run a single final test evaluation per chosen configuration with
`--stage baselines --partition test --selection <matching-B_selection.json>` and
a fresh output directory. That path reports each prespecified family separately
and does not select a winner from test scores or retrain based on test outcomes.
The final B_baselines.csv and neutralized test comparison remain to be integrated
after that step. Current shortcut results use validation only.

B5 requires reviewed coefficient categories and explanations of errors. B6 needs
verified related-work references and measured report sections. All four members
still need independent D gold-claim annotation; code does not substitute for that
team activity. No final test score, formal freeze, PR, notification or completed
team meeting is claimed here.
