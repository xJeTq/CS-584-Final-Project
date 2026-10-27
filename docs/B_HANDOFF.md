# B handoff for A/C — prepared, not externally sent

- B1-B5 local experiments and analysis are complete on member-b/lexical-baselines.
- Shared data: model-input-v3; use sample and manifest together. Manifest SHA-256:
  `2a55ba9d6cc0c32c9405f113f530a85558dee73041cf99735dfcc4dbd10f40c3`.
- [B_WORK.md](B_WORK.md) defines code structure, C's metric/normalization API and commands.
- [results/README.md](../results/README.md) lists final outputs and measured numbers.
- [B_ANALYSIS.md](B_ANALYSIS.md) explains stylistic shortcuts and five actual FP/FN cases.
- [B_EXPERIMENT_CHECKLIST.md](B_EXPERIMENT_CHECKLIST.md) records requirement acceptance.

For A: local experiments/analysis are finished; B6 sections and bibliography are integrated in report/main.pdf.
For C: use the shared metric and lexer-aware neutralization functions; never tune
from B's test outcomes. Original code remains available for D's line references.

The B local freeze and one-pass test ledger do not claim formal team sign-off.
Remote push is left to the user; teammate notification and independent team annotation remain separate.
Models remain local/ignored; original evaluated sources are preserved in
history/B_final_source/ so code cleanup does not rewrite experimental provenance.
