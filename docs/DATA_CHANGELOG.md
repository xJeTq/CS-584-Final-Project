# Data correction: model-input-v3 — October 26, 2026

The user authorized normal duplicate handling and a recorded change. No report,
bibliography, final test evaluation, Git commit or remote push is part of this change.

## What A reported and what B found

A's v2 pipeline already removed 807 duplicates using SHA-256 after removing all
Unicode whitespace while retaining comments. Its sampling log and report explicitly
excluded comment-varying/semantic duplicates from that guarantee. A also computed
`lexical_hash`, but did not use it as its final deduplication or split key.

B's comment removal exposed 489 redundant training inputs and 61 validation rows
matching a training input. Full-sample comment-free token hashing found 606
additional redundant rows. These are additional duplicates under the modeling
representation, not a claim that A failed to perform its documented whitespace step.

## Processing decisions

1. Hash the C/C++ lexer token sequence excluding comments. Preserve API case,
   numeric spelling, strings, character literals and raw-string contents. In
   particular, do not remove whitespace inside literals in this added stage.
2. Deduplicate globally, selecting a representative by SHA-256 priority of seed 42
   and source-qualified ID. Reject conflicting cohort targets; there were none.
   Keep each retained record's raw code and its own code-aligned explanation fields
   unchanged. Union prior source memberships for held-out-source provenance.
3. Compute `split_group` from the token sequence after the shared decompiler-name
   replacement. Three pairs remain lexically distinct but become identical under
   this transformation. Retain them, assigning whole groups to one partition.
4. Preserve existing evaluation boundaries instead of reshuffling previously scored
   validation into test. A group touching original validation stays in validation;
   otherwise a group touching original test stays in test; all others stay in
   training. Thus some training representatives move to a held-out partition, but
   zero original validation rows/groups move to test. Ratios remain near 80/10/10.
   Earlier models are discarded and must not be used for the corrected evaluation.
5. Regenerate the separate ExeBench/Dike held-out-source split by whole `split_group`,
   including all original source memberships. Use StratifiedGroupKFold (five folds,
   seed 42) for all new CV, recording each row's fold in `B_cv_manifest.csv`.

## Measured changes

| Measure | v2 | v3 |
|---|---:|---:|
| Sample rows | 13,112 | 12,506 |
| Benign-source targets | 3,997 | 3,997 |
| Malware-source targets | 9,115 | 8,509 |
| Training rows | 10,489 | 9,964 |
| Validation rows | 1,311 | 1,279 |
| Test rows | 1,312 | 1,263 |
| Pilot rows | 490 | 490 |

Current source counts: BODMAS 2,000; CodeNet 1,997; Dike 1,718; ExeBench 2,000;
MalwareBazzar 1,671; Sorel20m 2,000; xLangKode 1,120. The 606 additional exclusions
are Dike 100, MalwareBazzar 107 and xLangKode 399. There are 12,506 unique lexical
hashes and 12,503 neutralized groups. Both normal and source-held-out manifests
have zero crossing groups for legacy code hashes, lexical hashes and split groups.

## Current artifacts and history

- Current shared inputs remain `data/sample.parquet`, `data/pilot.parquet`, and
  `data/split_manifest.csv`, versioned by `data/DATA_VERSION.json`.
- Current profiles are `results/data_v3/D_*.csv` and matching `data/V3_*.csv`;
  `results/data_v3/D_repair.json` records hashes, counts, policies and checks.
- `D_duplicate_exclusions.csv` lists all 606 new exclusions and representatives.
  `D_id_mapping.csv` maps every v2 ID to its v3 representative and partition.
  `D_prior_duplicate_mapping.csv` resolves A's earlier 807 removed IDs through
  any replacement of their representative; no provenance is silently lost.
- `history/member-a-core-v2/` preserves the original data, manifest, A summaries
  and B validation/CV artifacts. Its B scores are superseded, not current results.
- Root `data/A_*`, `results/A_*`, the existing A report sections and `report/main.pdf`
  remain v2 historical artifacts. They must not be combined with v3 inputs.
  Report changes are deferred at the user's request. Legacy finalization/render
  scripts now refuse to restore their stale v2 claims over the active v3 data.

## Reproduce and validate

```bash
source .venv/bin/activate
python -m pytest -q
python scripts/validate_data.py
python scripts/fix_duplicate_leakage.py \
  --snapshot history/member-a-core-v2 --destination /tmp/cs584-v3-repeat
python -m src.train_baselines --stage pilot
python -m src.train_baselines --stage tune
python -m src.train_baselines --stage baselines \
  --selection results/B_tune_validation/B_selection.json
```

Use a fresh destination/output for deliberate repeats. The migration refuses to
overwrite an already corrected checkout. Current data validation checks all file
hashes, the historical snapshot, representative mappings, unchanged retained code,
label/source counts, group isolation and prior-validation reservation. Unit tests
cover order independence, conflicting labels, literal preservation, group-wise
held-out-source provenance and CV fold separation.

## Limits

The original archive is absent on this Mac; the correction starts from the checked-in
v2 representatives. It cannot restore any distinctions already collapsed by A's
whitespace-inside-literal normalization. Exact token and selected identifier
equivalence do not detect every semantic/near clone. Cohort labels, generated
wrappers, provenance/style shortcuts and limited evidence coverage remain issues.
At the end of the data-correction stage no test metrics had been computed;
the subsequent user-authorized B final evaluation is recorded separately in
results/B_experiment_lock.json and results/B_test_ledger.json. No formal team
freeze or colleague notification is claimed. C and D should use the current versioned shared inputs;
any earlier split-dependent work must be rerun or explicitly retained as historical.
