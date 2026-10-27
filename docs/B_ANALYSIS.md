# Member B experimental analysis — October 26, 2026

These are code/classification experiments and analysis notes. B6 incorporates these completed results into report/main.pdf and the verified bibliography.
For code structure and commands see B_WORK.md; for output paths/results see
../results/README.md. Reviewed error text is maintained in
../results/B_error_review_notes.json and exported by scripts/analyze_b_results.py.

## Fixed protocol

Current shared data are model-input-v3: 9,964 train, 1,279 validation and 1,263 test
rows. Comment-free token hashes are globally unique; neutralized-identifier groups
remain together in the main split, source-held-out manifest and five-fold CV.
Training uses code only. TF-IDF is fitted inside each training fold, never on
validation/test. Per-family C, penalty and class weighting are selected by mean
grouped training-CV macro-F1, and the primary family is selected by validation
macro-F1. Both select C=10, L2, no class weighting; threshold is fixed at 0.5.
The character family was selected before test. Training remains train-only;
validation was not added to final model fitting.

The user authorized completion of B's experiments in this chat. The precise data,
source code, final models, settings and selection rule were locked before test in
`results/B_experiment_lock.json`; this is a local B experiment freeze and does not
claim a team meeting or formal team sign-off. The ledger records exactly one test
prediction/evaluation pass for each baseline and the prespecified neutralized
character model. Saved probabilities support audits without another inference run.

## Baseline comparison

| Model | CV macro-F1 | Validation macro-F1 | Test macro-F1 | Test accuracy | Test AUROC | Benign recall | Malicious recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Token 1-2 TF-IDF + LR | 0.994569 | 0.993647 | 0.993601 | 0.994458 | 0.999849 | 0.992500 | 0.995365 |
| Character 3-5 TF-IDF + LR | 0.998735 | 0.998181 | 0.998173 | 0.998416 | 0.999971 | 1.000000 | 0.997683 |

The fixed character model makes two test errors (0 FP, 2 FN), while the token
model makes seven (3 FP, 4 FN). Character fragments can retain recurring naming
patterns when an entire token is rare or absent from the vocabulary; one selected
token-model FN has three decompiler-style identifiers that are all OOV. These
observations explain a plausible advantage on this benchmark but are not a causal
proof or a statistical significance claim. The comparison uses the same training
and evaluation partitions and the same binary metric implementation.

## Sensitivity

`results/B_sensitivity.csv` contains 24 configurations and all five fold scores.
Its `split*_test_score` columns are sklearn's names for held-out **CV folds inside
training**, not the final test partition. The optional sensitivity plot shows mean
plus/minus fold standard deviation, not confidence intervals.

- With L2 and no class weighting, increasing C from 0.1 to 10 raises mean CV
  macro-F1 from 0.977290 to 0.994569 for tokens and 0.993171 to 0.998735 for chars.
- At C=10 without weighting, L2 exceeds L1: token 0.994569 versus 0.992509;
  character 0.998735 versus 0.996901.
- At C=10/L2, balanced weights give 0.992626 (token) and 0.997808 (character), below
  the corresponding unweighted values. No weighting was retained despite the
  approximately 2.12:1 malicious/benign training-cohort imbalance.
- The character L1/balanced/C=0.1 setting scores 0.906736, illustrating that strong
  regularization plus weighting can materially change this lexical benchmark.
  Findings apply to this grid, seed and dataset; extra seeds were not required.

## Per-source accuracy of the preselected character model

| Source | Test rows | Correct | Accuracy |
|---|---:|---:|---:|
| CodeNet | 199 | 199 | 1.000000 |
| ExeBench | 201 | 201 | 1.000000 |
| BODMAS | 199 | 199 | 1.000000 |
| Dike | 186 | 186 | 1.000000 |
| MalwareBazzar | 176 | 175 | 0.994318 |
| Sorel20m | 189 | 189 | 1.000000 |
| xLangKode | 113 | 112 | 0.991150 |

Each source contains one cohort label. Therefore per-source accuracy is reported
as required; single-source AUROC is undefined. Any fixed-two-class macro-F1 near
0.5 in the raw per-source CSV reflects the absent class and should not be read as
overall balanced performance. Source-held-out model training remains an optional
stretch experiment; these rows evaluate sources seen during training.

## Shortcut interpretation (four sentences)

Replacing sub_<hex>, v<digits> and LODWORD with fixed placeholders changes
validation macro-F1 from 0.998181 to 0.997274, while test macro-F1 remains 0.998173.
The original character model has 13 decompiler-associated entries among its top
20 positive coefficients, and the neutralized model has 16 decompiler/placeholder
entries among its top 20 positive coefficients.
Replacement preserves identifier presence and multiplicity, and calling
conventions, types, formatting and other source cues remain available, so this
ablation does not remove all stylistic shortcuts.
The results demonstrate strong separation of these SBAN source-cohort targets,
while behavioral malware detection and generalization to new sources remain
unestablished.

## Coefficient review

`results/B_coefficients.csv` has the main character model's top 20 negative
(benign-associated) and top 20 positive (malicious-associated) coefficients.
All entries have one of the requested categories, a review note and up to three
actual training contexts. Supplementary token and neutralized tables have the
same 40-entry structure. Contexts are checked against each model's actual analyzer;
token evidence must be an active unigram/bigram, not an accidental substring.

| Table | Decompiler artifact | Generic token | Real API |
|---|---:|---:|---:|
| Primary character, 40 entries | 13 | 27 | 0 |
| Token, 40 entries | 11 | 29 | 0 |
| Neutralized character, 40 entries | 16 | 24 | 0 |

Character features such as sub_, ub_4 and _40 occur inside inspected sub_<hex>
names; the double-underscore prefix appears in calling-convention annotations.
Negative coefficients favor fragments of static/long and spacing/branch syntax.
The token model likewise emphasizes __golang, __cdecl, __stdcall, synthetic types
and temporary/argument names rather than a top-ranked verified API call. Short
fragments and conventions are not unique proof of decompilation or origin.
No feature was forced into the real-API category when it did not identify a
verified API; coefficients express conditional lexical associations, not security
explanations or causal effects. The review is Codex-assisted inspection, not a
claim that independent human annotators reviewed these tables.

## Five actual error examples

The preregistered sampling rule uses the two main-model test errors, then distinct
token test errors until five examples are available. All five examples are from
test; the supplement is explicitly identified and is not presented as five errors
by the main model. Full raw snippets, probabilities, OOV identifiers and signed
feature contributions are in `results/B_error_examples.csv`.

| Case | Model | Cohort error | Inspection and model evidence |
|---|---|---|---|
| MalwareBazzar b257536d... | Character | FN | Empty main returning zero; negative signature fragments and intercept dominate. The positive source-cohort label supplies no evidence of malicious behavior in this snippet. |
| xLangKode sub275:3217855 | Character | FN | A template prints a persistence message; print-related fragments plus the negative intercept produce a near-threshold benign decision. The snippet contains no visible implementation of persistence. |
| ExeBench 1386947 | Token | FP | Height-reader identifiers are OOV; result and result-related bigrams carry positive contributions that outweigh generic syntax. |
| Sorel20m d899a5f0... | Token | FN | All three sub_/byte_ identifiers are OOV; void and call punctuation dominate a short stub whose external callee body is unavailable. |
| ExeBench 564954 | Token | FP | isEnd/isend are OOV; empty-parameter, bool and return features give a positive score to a simple flag accessor. |

For each example, the signed TF-IDF coefficient products plus the intercept
reconstruct the saved model probability. This demonstrates how the linear model
arrived at its score; it does not establish the program's actual maliciousness.
Errors are against B1/M1 source-cohort targets, not adjudicated snippet labels.

## Deliverable boundary

Core B1-B5 experiments and analysis are locally complete. Token+character combined
features and source-held-out model evaluation are optional and were not run.
B6 is integrated in the course report and bibliography. Shared interfaces and a handoff
note are available, but no teammate message, remote push/PR, team sign-off,
independent D annotation or cross-member proofreading is claimed.
