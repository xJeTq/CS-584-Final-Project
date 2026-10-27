# B handoff prepared for A and C — not externally sent

B1-B5 experiments/analysis are complete locally on member-b/lexical-baselines.
Use model-input-v3 and manifest SHA-256
`2a55ba9d6cc0c32c9405f113f530a85558dee73041cf99735dfcc4dbd10f40c3`.
The B experiment was locally locked under the user's instruction before final
test; formal team sign-off is not claimed. Results, analysis and checks are in
results/B_baselines.csv, docs/B_ANALYSIS.md and results/B_experiment_checks.json.

## C interfaces

- `from src.eval import evaluate_binary`: pass numeric 0/1 true/predicted labels
  and optionally one malicious-class probability or decision score per row.
  It returns accuracy, macro-F1, both classes' precision/recall/F1/support, AUROC
  and confusion matrix. Class order is BENIGN=0, MALICIOUS=1; confusion rows are
  truth and columns prediction. Single-class AUROC is null.
- `from src.normalize import neutralize_decompiler_names`: the shared regex is
  `\b(?:(?P<function>sub_[0-9a-fA-F]+)|(?P<variable>v\d+)|(?P<macro>LODWORD))\b`.
  Apply via this lexer-aware function, which preserves comments/literals and
  changes only complete code identifiers into DECOMP_FUNCTION, DECOMP_VARIABLE
  and DECOMP_MACRO. An unrestricted regex substitution over strings differs
  from B's experiment and must not be described as the same transformation.
- `normalize_code` removes comments/collapses external whitespace; C's tokenizer
  remains its own checkpoint tokenizer. Keep original code for D's line numbers.
- Use current shared train/validation/test and split_group values. Never use B's
  final test outcomes to tune C. B's primary model and settings were selected on
  training-CV/validation before test.

## Two-line status for A

B1-B5 local experiments and analysis are finished; frozen token/character test
macro-F1 is 0.993601/0.998173 with one test pass per fixed model.
Report/bibliography integration is deferred at the user's request; actual remote
publication, teammate notification and team review remain to be arranged.

The models are saved locally under ignored artifacts/B_models/ for audit and
must not be committed as checkpoints. Five explained examples include both main
character errors plus three token errors; all model/partition identities are
explicit. The strongest coefficients indicate stylistic/source confounding,
and negligible neutralization delta does not establish behavioral detection.
