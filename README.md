# CS 584: Evidence-Grounded Malware Detection

Member A: **Anthony Curcio-Petraccoro**. This branch implements the **revised core Member A outline**, not completed B/C/D experiments. The v1 candidate remains recoverable at commit `28ba42c`; v2 changes the dataset and invalidates its old manifest checksums. Do not mix versions.

## Team handoff
The branch includes `data/pilot.parquet`, `data/sample.parquet`, `data/split_manifest.csv`, measured data tables, results, two figures and `report/main.pdf`. The pilot is 490 rows (70/source). Current sample counts and normalization/split settings are in [sampling_log.md](data/sampling_log.md) and `results/A_audit.json`; [inventory.md](data/inventory.md) records actual formats, join keys and metadata limitations. Use [docs/COMPLIANCE.md](docs/COMPLIANCE.md) for requirement status and [docs/TEAM_HANDOFF.md](docs/TEAM_HANDOFF.md) for the ready-to-share team note.

## Install and validate
Python 3.12, from this existing checkout:
```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.lock.txt
python -m pytest -q
python scripts/validate_data.py
```
Cloud instance: `source /workspace/.venvs/cs584/bin/activate`. Each cloud task already has an isolated checkout; do not create worktrees unless explicitly requested. No persistent service is required. Dependencies are pinned. CI runs fixture tests and checks real checked-in artifacts; local passing checks do not establish a GitHub CI outcome.

## Data contract
The six agreed columns are `id`, `source_dataset`, `code`, `label`, `nl_description`, `evidence`. **label is numeric: BENIGN=0, MALICIOUS=1**; `label_name` preserves text. These are the requested B1/M1 cohort targets, not independently adjudicated snippet truth. Generated explanation labels are separate. Feed code only to Task 1 models.

Whitespace-normalized SHA-256 hashes retain comments and remove all Unicode whitespace, following the revised outline. This includes whitespace within literals, so it is a dataset protocol rather than semantic equivalence. Drop duplicates globally by deterministic seeded priority and ID; mappings and pre-dedup source memberships are preserved. Raw code itself is unchanged. Comment-only/empty rows are excluded. Token statistics count C/C++ lexer tokens excluding comments; they are **not** CodeBERT subword lengths. Near/semantic duplicates remain outside the exact protocol.

`split` is the stratified approximately 80/10/10 main experiment (integer rounding). `held_out_split` is a separate stretch experiment holding out ExeBench/Dike, including representative rows whose original duplicate group touched either source. Join the manifest to Parquet on id. Never tune on test. Status is a versioned candidate ready for review; only the team can record its scheduled freeze.

## Reproduce from the archive
The public archive supplied by Anthony is retained at `/workspace/datasets/SBAN.zip`; SHA-256 is in `results/A_ingestion.json`. If absent:
```bash
python scripts/download_sban.py --output /workspace/datasets/SBAN.zip
```
Compare the printed checksum to `results/A_ingestion.json` before ingestion; `--sha256` also enforces an expected checksum. The public Google Drive large-file confirmation is handled by the downloader. No credentials are required for this shared link. Do not execute dataset code.

Use fresh output paths; existing artifacts are protected from accidental overwrite. To regenerate the branch artifacts deliberately, preserve the reviewed style notes, then:
```bash
python -m src.ingest_archive --archive /workspace/datasets/SBAN.zip --output data/raw --results results
python -m src.filter_quality
python -m src.load_sban --input data/raw/model_index.jsonl --held-out-benign ExeBench --held-out-malware Dike --overwrite
```
The archive adapter selects up to 2,000/source; xLangKode sub300 is scanned but excluded before selection due to its observed malformed representation. It uses sub275 and never pools alternate filtered releases. The pipeline removes empty/comment-only rows and global duplicates before splitting. Separate metadata requires source/subset/ID equality, stripping only a terminal `.c`; embedded metadata code must exactly equal source code. Mismatches remain in candidate fields. ExeBench NLD is ID-only. Quarantine is not proof every mismatch is an incorrect explanation.

Regeneration produces a **blank** style-review sheet; preserve or redo review before updating its checksum. Seven-source visual review has 10 examples/source. It is assisted observation, not verified provenance. `scripts/finalize_member_a.py` copies profile tables into data/, regenerates derived join/label summaries and the sampling log, and optionally fills fresh assisted style cues with `--review-style`; use that flag only when reviewing those examples. Rendering does not invent model results:
```bash
python scripts/finalize_member_a.py
python scripts/render_member_a.py
python scripts/validate_data.py
```

## Report
```bash
cd report
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```
The course template style is unchanged. A's sections have measured counts, joins, normalization, splits, seed, code/NLD/evidence missingness and character/token statistics. Section 4.5 follows the revised 20-claim core plan: rule/retrieval evaluation; LLM, NLI and all-rater kappa are dated future-work decisions. B/C/D empirical sections remain their responsibility. A compiled PDF is not a completed team submission.

## Collaboration and compute
Seed 42; `results/<member>_<experiment>.csv`; actual dated entries in CONTRIBUTIONS.md. A owns data/management; B TF-IDF/shortcuts; C CodeBERT or CPU fallback; D rule/retrieval verification. Use member branches and reviewed PRs; no force-pushes on shared branches. Report files are split by section/member.

No GPU is exposed here. C's GPU-versus-BiLSTM/1D-CNN fallback decision is due Oct 29; torch/transformers/datasets and model training validation are part of C's outstanding setup. All four members must independently label the 20-claim gold set and proofread another section. Schema review Oct 27, split/rubric freeze Oct 30, gold reconciliation Nov 2, unfinished-work collection Nov 4, draft merge Nov 5 and final checks Nov 6–7 remain team checkpoints. No completed meeting, agreement, contribution or notification is invented. Do not commit full archives, executable binaries, credentials or model checkpoints.
