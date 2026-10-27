# Active data version

Read `DATA_VERSION.json` first. The active shared sample, pilot and manifest are
**model-input-v3**, corrected for comment/token and neutralized-identifier leakage.
Current profiles use `V3_*.csv` here and `results/data_v3/`.

`A_*.csv`, `A_*summary.json` and A's original `inventory.md` describe the **v2**
sample and ingestion audit. Their provenance is preserved, but their counts are
not current. The old `sampling_log.md` is retained as A's explicit record of its
whitespace-only policy; see `docs/DATA_CHANGELOG.md` for the superseding policy.
Full v2 sample and manifest snapshots are under `history/member-a-core-v2/data/`.
