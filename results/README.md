# Experiment results

| Experiment | Read first | Supporting outputs |
|---|---|---|
| A · Data | [v3 audit](data_v3/D_repair.json) | Source profiles, duplicate exclusions, representative IDs and group checks in `data_v3/`. First-stage ingestion statistics in `A_ingestion.json`. |
| B · Classification | [Test metrics](B_baselines.csv), [sensitivity](B_sensitivity.csv), [identifier replacement](B_shortcut.csv) | `B_final_test/` contains per-sample predictions and metrics. `B_tune_validation/` contains the selection and fold assignments. `B_pretest/` holds pre-test validation predictions and coefficient inputs. [Reviewed errors](B_error_examples.csv) and [coefficient interpretation](../docs/B_ANALYSIS.md). |
| C · Classification | [CodeBERT runs](C_codebert.csv), [shared comparison](C_comparison.csv), [paired disagreements](C_disagreements.csv) | `C_runs/` contains predictions, training logs and environment details. `C_seqlen.csv`, `C_truncation.csv` and `C_shortcut.csv` cover length and identifier effects. [Two reviewed cases](C_disagreements.md). |
| D · Verification | [Four-class metrics](D_verification_summary.csv), [claim-level predictions](D_verifier_final.csv) | [File agreement](D_annotation_agreement.csv), [retrieval diagnostics](D_retrieval_diagnostics.csv), [literal item presence](D_grounding.csv), [reviewed explanations](D_explanation_review.csv) and [extraction spot check](D_extraction_spotcheck.csv). |

The B and C test ledgers record the evaluated configurations. The B source snapshot contains the two original modules whose hashes differ from the maintained code.
