# Ready-to-share team handoff (not an externally sent message)

Anthony's revised Member A artifacts are on `member-a/data-pipeline`. Pull that branch together; do not combine its Parquet files with the previous v1 manifest. `data/pilot.parquet` has 490 rows; `data/sample.parquet` is globally deduplicated. Both are checked in. Run `python -m pytest -q` and `python scripts/validate_data.py` after installing requirements.lock.txt.

Targets are numeric `label` (BENIGN=0/MALICIOUS=1), with `label_name` as text. Task 1 uses code only. The schema contains provenance, candidate mismatch fields and join-status flags: read inventory.md before using explanations. Hashes strip whitespace and retain comments; removed duplicates map to representatives in results/A_duplicate_exclusions.csv. The manifest provides main and separate held-out experiments; no tuning on test.

Oct 27: review schema, ID suffix mapping, label policy, xLangKode release exclusion and conservative evidence joins. Oct 30: approve and record the manifest checksum in data/DATA_VERSION.json at the actual split/rubric freeze. It is a candidate until then. C: confirm GPU or the specified CPU fallback by Oct 29. All four members: independently annotate D's 20 gold claims before Nov 2 reconciliation. B/C/D: send Anthony actual contributions and a two-line unfinished-work list by Nov 4; include optional LLM/NLI/kappa/other stretch status. Nov 5: merge measured report sections; Nov 6–7: independently proofread, verify numerical claims and compile.

This file supplies the communication content. It does not claim that B/C/D received a message or that a sync took place.
