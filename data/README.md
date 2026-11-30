# Experimental inputs

| File | Contents |
|---|---|
| `sample.parquet` | 12,506 unique classifier inputs. Original source text, source ID, cohort, joined explanation fields and grouping hashes. |
| `pilot.parquet` | 490 snippets, 70 from each collection. Partition assignments come from the shared manifest. |
| `split_manifest.csv` | Main and source-held-out partitions by ID. The published classifier results use the main split. |
| `DATA_VERSION.json`, `V3_*.csv` | Version and fingerprints, label counts, source composition, lengths and metadata coverage. |
| [First-stage snapshot](../history/member-a-core-v2/) | Inputs and original audit used to reproduce the additional 606 duplicate exclusions and preserve held-out group assignments. |

Targets are BENIGN = 0 and MALICIOUS = 1 by source cohort. Each model uses code only. Verification uses original numbered lines. See the [archive inventory](inventory.md) and [deduplication record](../docs/DATA_CHANGELOG.md).

The processed sample is sufficient for the experiments. To inspect the upstream archive separately, use the [SBAN resource](https://www.unb.ca/cic/datasets/sban-dataset-2025.html). The supplied downloader retrieves the processed archive used for this project.

```bash
python scripts/download_sban.py --output data/raw/SBAN.zip --sha256 51c5d24aeadc519246f183956ee5157cce426e856c5a5f9176c12c904bae9c13
python -m src.ingest_archive --archive data/raw/SBAN.zip --output data/raw --results data/raw/audit
```
