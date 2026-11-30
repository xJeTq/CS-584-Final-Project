# CS 584 · Evidence-grounded malware detection

Two experiments use the SBAN source-code collection. The classifiers predict the source cohort from code. The verification experiment checks claims in SBAN explanations against the original numbered lines. The complete experimental inputs and recorded predictions are included. [Dataset source](https://www.unb.ca/cic/datasets/sban-dataset-2025.html)

| Workstream | Implementation | Final output |
|---|---|---|
| A · Data preparation | `src/ingest_archive.py`, `src/load_sban.py`, `src/prepare_splits.py` | 12,506 unique snippets across seven sources. The grouped split contains 9,964 training, 1,279 validation and 1,263 test examples. [Data guide](data/README.md) |
| B · Lexical classification | `src/normalize.py`, `src/features.py`, `src/train_baselines.py` | Test macro-F1 is 0.9936 for token TF-IDF and 0.9982 for character TF-IDF. [Scores](results/B_baselines.csv) |
| C · Contextual classification | `src/C_train_codebert.py`, `src/C_truncation.py`, `scripts/C_analyze.py` | CodeBERT and character TF-IDF each correctly classify 1,261/1,263 test snippets. Fixed-checkpoint identifier neutralization lowers CodeBERT macro-F1 to 0.9864. [Model comparison](results/C_comparison.csv) |
| D · Claim verification | `src/D_verifier.py`, `src/D_grounding.py`, `scripts/review_d_annotations.py` | On 20 claims, the identifier rule assigns 4 correct support labels (macro-F1 0.1267). Line TF-IDF retrieves a gold citation for 17. [Claim results](results/D_verifier_final.csv) |

## Inspect the submission

Use Python 3.12 or 3.13. Run from the project root. The checks use saved predictions and require only the core dependencies.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python scripts/check_b_experiments.py
python scripts/check_results.py
```

The B check also validates dataset hashes, split isolation and the model-selection record. With the original fitted B models installed under `artifacts/B_models/`, add `--with-models` to verify the weights and coefficient rankings. [Results index](results/README.md) · [Annotation inputs and rubric](docs/member_d/README.md)

## Reproduce the experiments

- **A.** Rebuild the prepared data in a new directory with `python scripts/fix_duplicate_leakage.py --destination /tmp/cs584-v3-rebuild`. It uses the verified first-stage inputs included in the package. The [data guide](data/README.md) describes raw ingestion.
- **B.** For new training, copy the requirements files, `src/`, `scripts/` and `data/` to a fresh working directory and create `results/`. From that directory run the commands below. They fit the pilot, select features using training-only five-fold CV, evaluate validation, freeze the selection and score the held-out set. The completed run records one test evaluation per model. To reproduce reviewed coefficient and error exports after training, copy `results/B_error_review_notes.json` into the new results directory and run `python scripts/analyze_b_results.py`.
- **C.** In the fresh B experiment directory, install `requirements-C.txt` in addition to the core dependencies and run `bash scripts/C_run_all.sh`. The training run uses the pretrained `microsoft/codebert-base` model. Run `python scripts/C_analyze.py` on the supplied predictions for the CPU-only comparison.
- **D.** Regenerate the reviewed gold, agreement counts, retrieval diagnostics and evidence-item results using the commands in the [verification guide](docs/member_d/README.md).

```bash
python -m src.train_baselines --stage pilot
python -m src.train_baselines --stage tune
python -m src.train_baselines --stage baselines --selection results/B_tune_validation/B_selection.json
python scripts/finalize_b_experiments.py prepare
python scripts/finalize_b_experiments.py test
```

## Submission

Run `python scripts/package_final.py` to create `dist/CS584-final.zip` with the implementation, tests, data, annotations and results. The course report is a separate submission from [Overleaf](https://www.overleaf.com/project/6ad99cc1d54aac6ac80eaf78). [Team roles](CONTRIBUTIONS.md)
