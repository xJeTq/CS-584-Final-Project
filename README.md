# CS 584: Evidence-Grounded Malware Detection

Member A is **Anthony Curcio-Petraccoro**. The B/C/D name mapping remains unconfirmed.

## Current handoff
Real SBAN preparation is complete for a **candidate** sample and split: 19,280 rows, a 490-row pilot (70/source), seven sources, two figures, profiles and a verified inventory. See [inventory](data/inventory.md), [sampling log](data/sampling_log.md), [contributions](CONTRIBUTIONS.md), and `results/A_*.csv`. Team schema review and split freeze remain outstanding. B/C/D model/verification experiments have not been run.

## Python setup
Python 3.12; from this existing checkout:
```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.lock.txt
python -m pytest -q
```
Cloud instance: `source /workspace/.venvs/cs584/bin/activate`. Do not create worktrees unless explicitly requested. Seed is 42. Five fixture tests cover ingestion, malformed control characters, joins, quarantining, sampling and group isolation. Real artifact validation is separate:
```bash
python scripts/validate_data.py
```

## Obtain/reproduce data
Anthony supplied a working public download link for `SBAN.zip`. The current instance retains it at `/workspace/datasets/SBAN.zip`. Archive SHA-256 is in `results/A_ingestion.json`. To download if absent:
```bash
python scripts/download_sban.py --output /workspace/datasets/SBAN.zip --sha256 "$(python -c 'import json; print(json.load(open("results/A_ingestion.json"))["archive_sha256"])')"
```
Google Drive may show its standard large-file scan confirmation; the downloader handles that public form. Registration on the original CICResearch website is a separate route. No passwords, cookies or tokens are required for the supplied link. All dataset code is treated as text; do not execute it.

From the checkout, on a fresh output tree:
```bash
python -m src.ingest_archive --archive /workspace/datasets/SBAN.zip --output data/raw --results results
python -m src.filter_quality
python -m src.load_sban --input data/raw/model_index.jsonl --held-out-benign ExeBench --held-out-malware Dike
```
The initial index includes selected xLangKode sub300 records; the model index quarantines that malformed release. The initial per-source cap is 3,000, so the quality-filtered xLangKode sample is smaller. Comment-only rows are excluded. Separate metadata joins strip only a terminal `.c` and require exact embedded code equality where available. Mismatches remain in candidate columns. **Targets are B1/M1 provenance labels, not independently validated snippet maliciousness.** Generated final labels are preserved separately. Raw inventories and alternate filtered releases are never silently pooled.

Commands refuse to overwrite raw indexes or existing artifacts by default. Use a separate output tree for independent reproduction; `src.load_sban --overwrite` is for deliberate regeneration. Preserve the reviewed `results/A_style_review.csv` before regenerating; the pipeline emits a blank sheet, so it must be reviewed again before updating audit checksums. The current style review is an assisted visual assessment, not proof of provenance. The report renderer reads existing measured artifacts:
```bash
python scripts/render_member_a.py
```

`data/sample.parquet` and `data/pilot.parquet` are local handoff artifacts, excluded from Git along with raw archives/indexes. Share these through team-approved storage; their checksums and the manifest are tracked. Teammates can also reproduce them using the shared archive and scripts. Do not commit credentials, binaries or model checkpoints.

## Splits and collaboration
Join `data/split_manifest.csv` to the sample on `id`. Columns `split` and `held_out_split` define separate experiments. No hash group crosses train/validation/test within either experiment. Source-held-out test includes all groups touching ExeBench or Dike, including overlapping rows from other sources. The main split stratifies unique groups approximately 80/10/10; row ratios differ because duplicate group sizes vary. Never tune on either test set. Task 1 inputs are code only, never explanations/evidence/labels.

Use member branches and reviewed pull requests; do not force-push shared branches. Suggested branches: `member-a/data-pipeline`, `member-b/baselines`, `member-c/codebert`, `member-d/verification`. A owns data and management; B lexical baselines and shortcuts; C CodeBERT and reproducibility; D claims and verification. Report files are separated by section and member. Add actual dated work to CONTRIBUTIONS.md; use `results/<member>_<experiment>.csv` with seed, split checksum and settings. All four members independently annotate D's gold set. Do not fabricate contributions, labels, agreement or results.

Targets: Oct 27 schema review; Oct 30 freeze; Nov 2 annotation reconciliation; Nov 5 merge; Nov 6–7 final checks. These meetings have not been claimed as completed.

## Report
```bash
cd report
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```
The course NeurIPS style is copied unchanged from the uploaded ZIP. A's measured sections include real counts, missing rates, code lengths and two figures. B/C/D empirical sections and final conclusions remain pending. The entire report is not submission-ready merely because it compiles or exceeds four pages.

## Compute limitations
No GPU is exposed in this instance (`nvidia-smi` absent). CPU data/baseline work is available; C still needs a GPU environment, compatible torch/transformers and a CodeBERT download smoke test. LLM access/credentials depend on D's chosen verifier. Those capabilities are not claimed ready.
