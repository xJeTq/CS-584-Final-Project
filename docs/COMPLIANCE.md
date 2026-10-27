# Revised Member A compliance checklist

Historical v2 checklist. The user authorized the model-input-v3 leakage correction
on October 26; see `docs/DATA_CHANGELOG.md` and `data/DATA_VERSION.json` for current
counts, grouped partitions/CV and validation. A's reported whitespace-stage
results below remain a record of that earlier delivery, not v3 dataset statistics.

Basis: the latest attached **Midterm Execution Plan: Members A–D (core scope)** and the Candidate Project 4 malware writeup. This distinguishes verified technical delivery from actual team events. It does not certify a completed team project or guarantee absence of all defects.

| Requirement | Delivered evidence / status |
|---|---|
| Shared folders, per-section report, requirements, seed 42, contribution log | Present; separate member-owned report files and documented review workflow. Team agreement itself is not fabricated. |
| A1: seven sources and five malware NLD/evidence components inspected | Full source/metadata scans, formats, filenames, separate reasoning/conclusion/evidence fields and verified ID mapping in data/inventory.md and A_ingestion.json. Presentation at Oct 27 sync pending. |
| A2: six agreed columns and numeric B1=0/M1=1 | `label` is 0/1; `label_name` retains text; generated labels remain separate. Pilot has 490 rows, 70/source. Parquet is included in the branch. Ready-to-send handoff is in TEAM_HANDOFF.md; no external message is claimed. |
| A3: selected downloads; about 2k/source; empty rows logged | Archive retained; no assembly/binary is extracted/executed. Initial sample is 14,000 rows, 2,000/source, using only readable xLangKode sub275. Sixteen empty CodeNet source rows were excluded before the cap; 81 comment-only selected rows were removed. Malformed sub300 and alternate releases are documented. |
| A4: whitespace hashes, global/per-source duplicate counts and removal | 807 duplicates removed from 13,919 eligible rows; 13,112 unique rows remain. Removal/representative mappings, source memberships and per-source counts are logged. Normalization strips whitespace and retains comments; semantic equivalence is not asserted. |
| A4: stratified 80/10/10 seed-42 split | Main counts 10,489/1,311/1,312; per-class proportions verified within integer rounding. Manifest and sample included. Stretch held-out split retains original group-source memberships. Team Oct 30 freeze/announcement pending. |
| A5: profiles, missingness and lengths | Source/class counts; code/NLD/evidence missingness; characters and explicitly defined lexical tokens per class. Summaries mirrored in data/. Two measured figures; ten assisted style observations/source. |
| A6: Sections 3.1, 4.1, 4.5 and 5 | Measured schema, joins, sampling, deduplication, splits and seed; real tables/figures. Future work explicitly includes LLM, NLI, four-rater kappa and stretch decisions with dates, following the revised 20-claim rule/retrieval plan. B/C/D unfinished-work collection and actual contributions remain team inputs, not invented facts. |
| A7: course template, current date, >=4-page PDF | Current report compiles twice to six pages; dated October 26, 2026. Leftover-phrase search has no listed banned phrase matches in report/sections. Final integration with B/C/D results and independent proofreading remain pending. |
| Shared GPU confirmation | No GPU exposed. C's GPU/CPU fallback decision is explicitly scheduled for Oct 29; not claimed as complete. |

## Verification

`python -m pytest -q`: seven tests pass, including malformed evidence control characters, quarantine, pre-cap release exclusion, deduplication, deterministic sampling and cross-source representative provenance. `python scripts/validate_data.py` checks checked-in real artifacts, numeric labels, cap, duplicate uniqueness/mappings, row-stratified splits, held-out membership, length/missing-rate tables, data/results equality, required wording and SHA-256 checksums. `bash scripts/build_report.sh` compiles the course-template report twice. See results/A_validation.json for the measured validation record. Matplotlib emits dependency deprecation warnings; no test fails.

## Remaining actual team actions

Confirm B/C/D name mappings and actual contributions; send the prepared handoff to colleagues; review schema; confirm C's compute/fallback; conduct scheduled split/rubric freeze and gold annotation/reconciliation; collect unfinished work by Nov 4; integrate B/C/D results and independent proofreading. These actions cannot be marked completed by code generation or by publishing a branch. No Slack/email message or meeting announcement was sent.

## Scope of the malware writeup

The data workflow supports the classification and evidence-verification project, with explicit label/provenance and code/evidence mismatch caveats. Actual classifiers, scored rule/retrieval verifiers, gold labels, agreement, grounding rate and case studies belong to B/C/D's outstanding work. The full course project is not presented as complete.
