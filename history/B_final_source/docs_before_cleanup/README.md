# CS 584: Evidence-Grounded Malware Detection

Part 1: **Anthony Curcio-Petraccoro**.

## Active data correction — model-input-v3

The shared `data/sample.parquet`, `pilot.parquet` and `split_manifest.csv` now use
comment-free token deduplication and grouped evaluation boundaries: 12,506 rows
(9,964 train / 1,279 validation / 1,263 test). New CV uses StratifiedGroupKFold.
See [docs/DATA_CHANGELOG.md](docs/DATA_CHANGELOG.md) for the authorized correction,
606 additional exclusions, group rules, historical artifacts and reproduction.
`data/DATA_VERSION.json` is the active contract. Current profiles are under
`results/data_v3/` and `data/V3_*.csv`. Original A summaries, the sections/PDF and
the historical instructions below refer to v2; report updates are deferred.
Old B scores are archived under `history/member-a-core-v2/results/` and must not
be presented as current performance. New run commands are in docs/B_WORK.md.

## Original Member A v2 handoff (historical)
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

`code_hash` retains A's legacy whitespace-normalized SHA-256 for provenance.
The active v3 deduplication key is `lexical_hash`, which hashes comment-free C/C++
token sequences and preserves literal contents. `split_group` also normalizes the
specified decompiler identifiers, keeping those variants together in splits/CV.
Mappings, source memberships and raw code are preserved. Token statistics count
lexer tokens, not CodeBERT subwords. Semantic clone detection remains outside scope.

`split` preserves whole existing evaluation groups near 80/10/10; observed validation
groups were not reassigned to test. `held_out_split` separately holds out ExeBench/Dike,
including groups whose original memberships touched either source. Join on id.
Never tune on test. B's local final experiment is locked by hash under the user's
instruction; this does not claim the team's scheduled meeting/freeze occurred.

## Original v2 archive workflow (historical)
The public archive supplied is retained at `/workspace/datasets/SBAN.zip`; SHA-256 is in `results/A_ingestion.json`. If absent:
```bash
python scripts/download_sban.py --output /workspace/datasets/SBAN.zip
```
Compare the printed checksum to `results/A_ingestion.json` before ingestion; `--sha256` also enforces an expected checksum. The public Google Drive large-file confirmation is handled by the downloader. No credentials are required for this shared link. Do not execute dataset code.

Use fresh output paths; existing artifacts are protected from accidental overwrite.
The legacy loader/finalizer must not overwrite the active corrected data. The
following commands describe how v2 was produced, not how to regenerate active v3:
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

## Member B lexical baselines

See [docs/B_WORK.md](docs/B_WORK.md) for the A handoff audit, shared metric API,
preprocessing choices, run commands and remaining work. `python -m
src.train_baselines --stage pilot` runs only the pilot's existing train/validation
IDs; `--stage tune` performs training-only five-fold CV; `--stage baselines`
reports candidate-split validation baselines and shortcut diagnostics. Each run
records data/code hashes and refuses to overwrite an existing result directory.
Final B test evaluation is now complete under `results/B_experiment_lock.json`,
with one pass/model recorded in `results/B_test_ledger.json`. Do not rerun test
prediction: use `python scripts/check_b_experiments.py` to verify saved results.
See [docs/B_ANALYSIS.md](docs/B_ANALYSIS.md) and
[docs/B_EXPERIMENT_CHECKLIST.md](docs/B_EXPERIMENT_CHECKLIST.md) for final findings
and local B1-B5 acceptance. Report/bibliography and external publication are deferred.
