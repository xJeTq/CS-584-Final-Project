# CS 584: Evidence-Grounded Malware Detection

The project studies two tasks: classify source-code snippets as benign/malicious,
and verify whether natural-language security explanations are supported by code.
The shared `main` branch contains A's data pipeline, B's lexical experiments,
C's CodeBERT experiments, and D's verification pilot and grounding analysis.

## Current state

- **Data:** model-input-v3, 12,506 rows; train/validation/test = 9,964/1,279/1,263.
  Read [data/DATA_VERSION.json](data/DATA_VERSION.json) before combining artifacts.
- **B result:** character TF-IDF + logistic regression reaches **99.84% test accuracy**,
  with 0 false positives and 2 false negatives among 1,263 test samples.
- **C result:** CodeBERT also reaches 0.9982 test macro-F1 and 99.84% accuracy;
  identifier neutralization lowers its macro-F1 to 0.9864 with the checkpoint fixed.
- **D pilot:** rule label agreement 4/20, rule evidence hits 11/20, and TF-IDF
  top-three evidence hits 16/20 against one pilot reference annotation.
  Evidence-item textual presence is 4,425/6,630 (66.74%).
- **Next shared task:** all four members independently annotate the same 20 claims,
  then D computes agreement and coordinates the final reference labels.
- **Interpretation:** source/decompiler-style features remain predictive;
  evidence-item presence and claim correctness are evaluated separately.

## A-D workstreams and annotation handoff

| Role | Member | Main work / documentation | Personal annotation file |
|---|---|---|---|
| A | Anthony Curcio-Petraccoro | Data pipeline and integration; [data](data/README.md) | [A workbook](docs/member_d/annotations/A/claim_annotation_A.xlsx) |
| B | Haowei Yuan | Lexical baselines and analysis; [B guide](docs/B_WORK.md) | [B workbook](docs/member_d/annotations/B/claim_annotation_B.xlsx) |
| C | Sheerin Raina | CodeBERT and model comparison; [C guide](docs/C_WORK.md) | [C workbook](docs/member_d/annotations/C/claim_annotation_C.xlsx) |
| D | Kai Wei | Verification, grounding and annotation coordination; [D guide](docs/member_d/README.md) | [D workbook](docs/member_d/annotations/D/claim_annotation_D.xlsx) |

**Each person labels all 20 claims (D01-D20), not a five-claim subset.**
Read the [annotation rubric](docs/member_d/annotation_rubric.md), fill only Label,
Evidence lines and Notes in your own workbook, and return it at the same path.
The [D guide](docs/member_d/README.md) includes pull/branch/push commands, column
instructions, submission checks, and the agreement/reconciliation procedure.
A's finalized workbook contains all 20 judgments, evidence lines and rationales. Its preparation conditions, including prior pilot exposure, are recorded in its directory; this does not assert a protocol-eligibility verdict. B's 20 entries are populated; C's workbook remains blank. D's workbook contains the existing 20-claim pilot
reference copied from the [original pilot workbook](docs/member_d/claim_annotation_codex.xlsx). Kai should confirm
its authorship and independent-annotation status before it enters team agreement
calculations; otherwise, complete an independent copy of the blank template.

## Report editing and snapshots

The current report is edited in
[Overleaf: CS 584 - Midterm Project](https://www.overleaf.com/project/6ad99cc1d54aac6ac80eaf78).
Use Overleaf for prose, tables, figure placement, and compilation. Keep code,
experimental outputs, and annotation submissions in this repository.
At midterm/final submission milestones, export both the Overleaf source ZIP and
compiled PDF into a versioned directory under `report/releases/` and commit them
together. Daily edits do not need to be duplicated in the repository.

The repository report is an integration working draft with updated A-owned sections; it is not the live Overleaf version or a final submission. The supplied midterm PDF and the working-draft release have separate, explicit provenance. See [report/README.md](report/README.md)
for the snapshot policy and existing build tools.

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
actual contributions in CONTRIBUTIONS.md. All-member D annotation, proofreading
and report integration remain team tasks. Never execute dataset source code or
commit full archives, executable binaries, credentials or model checkpoints.

## Remaining plan toward final submission

1. **All members:** complete the required independent annotation round; A's 20-claim submission is complete, with reference exposure disclosed; independent annotation and blinded annotation are distinct concepts. Submit the 20 annotations in the
   A/B/C/D paths above. Keep original labels unchanged after submission.
2. **D + team:** compute raw label agreement from the four original submissions,
   review every disagreement, and freeze `docs/member_d/gold_claims.csv` with
   agreed labels and original code-line evidence. Keep a reconciliation log.
3. **D:** evaluate both verifiers on the reconciled references; save final scores
   separately from the pilot. Complete the explanation-review log, claim-extraction
   spot check, and the case covering an ambiguous string. See the D guide for paths.
4. **A-D:** update the Overleaf results, abstract, conclusion, contributions and
   timeline from the final artifacts; cross-review another member's section.
5. **A coordinates:** verify code/data/result consistency, check installation and
   compilation, export the final source/PDF snapshot, and prepare the final code
   submission. Check the instructor's final-specific format and deadline rules.
6. **All members:** prepare presentation slides, assign speaking parts, and rehearse.

Optional extensions after the core work: source-held-out classification, additional
seeds, combined lexical features, and an NLI-based verifier. These do not block
the current annotation and final-evaluation workflow.

## Anthony integration handoff

See [docs/member_a/DELIVERY.md](docs/member_a/DELIVERY.md) for the annotation review provenance, read-only metric checks, working report release and remaining external/team actions. `python scripts/check_a_handoff.py` checks the A additions without model training or inference.
