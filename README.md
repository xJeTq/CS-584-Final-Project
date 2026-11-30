# CS 584: Evidence-Grounded Malware Detection

The project studies two tasks: classify source-code snippets as benign/malicious,
and verify whether natural-language security explanations are supported by code.
The shared `main` branch contains A's data pipeline, B's lexical experiments,
C's CodeBERT experiments, and D's verification, grounding and claim-level review.

## Current state

- **Data:** model-input-v3, 12,506 rows; train/validation/test = 9,964/1,279/1,263.
  Read [data/DATA_VERSION.json](data/DATA_VERSION.json) before combining artifacts.
- **B result:** character TF-IDF + logistic regression reaches **99.84% test accuracy**,
  with 0 false positives and 2 false negatives among 1,263 test samples.
- **C result:** CodeBERT also reaches 0.9982 test macro-F1 and 99.84% accuracy;
  identifier neutralization lowers its macro-F1 to 0.9864 with the checkpoint fixed.
- **D results:** the four original files agree on 96/120 label pairs and on all four labels for 12/20 claims. The code-reviewed reference yields 4/20 correct rule labels, 10/20 rule evidence hits and 17/20 TF-IDF top-three hits. The evidence presence rate is 4,425/6,630 (66.74%).
- **Deliverables:** [D outputs and protocol](docs/member_d/README.md), [compiled report](report/main.pdf), [release instructions](report/README.md) and [presentation](report/presentation/slides.pdf).
- **Interpretation:** source/decompiler-style features remain predictive;
  evidence-item presence and claim correctness are evaluated separately.

## A-D workstreams and annotation handoff

| Role | Member | Main work / documentation | Personal annotation file |
|---|---|---|---|
| A | Anthony Curcio-Petraccoro | Data pipeline and integration; [data](data/README.md) | [A workbook](docs/member_d/annotations/A/claim_annotation_A.xlsx) |
| B | Haowei Yuan | Lexical baselines and analysis; [B guide](docs/B_WORK.md) | [B workbook](docs/member_d/annotations/B/claim_annotation_B.xlsx) |
| C | Sheerin Raina | CodeBERT and model comparison; [C guide](docs/C_WORK.md) | [C workbook](docs/member_d/annotations/C/claim_annotation_C.xlsx) |
| D | Kai Wei | Verification, grounding and annotation coordination; [D guide](docs/member_d/README.md) | [D workbook](docs/member_d/annotations/D/claim_annotation_D.xlsx) |

All four paths contain 20 ratings. A had pilot exposure, B was prepared under delegation, C was submitted separately, and D contains the pilot judgments. The [reconciliation log](docs/member_d/reconciliation.csv) records all original labels and citations alongside the code-reviewed decision. The integration lead authorized the final reference review. D's independent provenance is unconfirmed.

## Report and release

Haowei coordinates final data processing, figures, the report and code integration. The [report guide](report/README.md) identifies the current local build, source archive and course package. The [shared Overleaf project](https://www.overleaf.com/project/6ad99cc1d54aac6ac80eaf78) hosts collaborative editing.

## Where to look

| Location | Purpose |
|---|---|
| [src/](src/) | Reusable preprocessing, features, metrics, CV and diagnostic helpers |
| [scripts/](scripts/) | Data repair, final evaluation, analysis and acceptance entry points |
| [docs/B_WORK.md](docs/B_WORK.md) | Core code structure, public APIs and run commands |
| [results/README.md](results/README.md) | Classification and verification output index |
| [docs/B_ANALYSIS.md](docs/B_ANALYSIS.md) | Sensitivity, shortcut and error interpretation |
| [report/README.md](report/README.md) | Overleaf editing policy, release snapshots and historical build instructions |
| [docs/B_EXPERIMENT_CHECKLIST.md](docs/B_EXPERIMENT_CHECKLIST.md) | Requirement-by-requirement B1-B5 checklist |
| [docs/DATA_CHANGELOG.md](docs/DATA_CHANGELOG.md) | 606 added duplicate exclusions and grouped-split correction |

## Install and check

The local B run used Python 3.13.13; CI uses Python 3.12. Dependencies are pinned.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
python -m pytest -q
python scripts/validate_data.py
python scripts/check_b_experiments.py
```

The last command audits saved predictions and local frozen models; it performs
no fitting or test inference. Full model-level auditing requires the ignored
`artifacts/B_models/` files produced locally during final preparation. Do not
commit model checkpoints. See B_WORK.md for fresh-run training commands.
The lockfile includes `openpyxl==3.1.5` and its `et-xmlfile==2.0.0` dependency for
D's workbook reader. CodeBERT training also requires `requirements-C.txt`.
Annotation itself only needs a spreadsheet editor; no Python setup is required.

## Data and experiment rules

Classifiers use code only, with BENIGN=0 and MALICIOUS=1 source-cohort targets.
Global comment-free token deduplication and grouped folds prevent the specified
base/neutralized representations from crossing partitions. Preserve original code
for D's evidence lines. The shared seed is 42; never tune on final test outcomes.

B's completed experiment is fixed by `results/B_experiment_lock.json`; its ledger
records one test pass per model. Code cleanup preserves the evaluated source in
`history/B_final_source/`, without changing the original lock, models or results.
Original A/v2 artifacts and old B scores are historical; see [data/README.md](data/README.md).
Archive-ingestion records remain in [data/inventory.md](data/inventory.md).

Use member branches and reviewed PRs; do not force-push shared branches. Record
actual contributions in CONTRIBUTIONS.md. The final reference review, predictions and report are linked above. Never execute dataset source code or
commit full archives, executable binaries, credentials or model checkpoints.

## Final handoff

1. The final scoring reference is frozen after delegated review. Kai can confirm pilot authorship for the interpretation of file agreement; any later team revisions should receive a new version.
2. Cross-review the report and verify that the reviewed reference is described consistently. The optional source-held-out experiment, additional seeds and more expressive verifiers are future work.
3. Use the [speaker notes](report/presentation/README.md) for the team rehearsal. Confirm speaking assignments and the presentation slot with the team.
4. Submit the report, implementation and required inputs through the course portal by **December 15, 2026 at 11:59 p.m.** Check the final PDF against the version being submitted.
