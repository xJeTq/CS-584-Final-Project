# Verified SBAN inventory

Archive: `SBAN.zip`, 2,088,146,338 bytes; SHA-256 `51c5d24aeadc519246f183956ee5157cce426e856c5a5f9176c12c904bae9c13`. Downloaded from Anthony’s shared Google Drive link. Original archive is retained at `/workspace/datasets/SBAN.zip`; files are read as data without extraction or execution.

## Actual files and formats

| Source | Component | File | Format | Records (metadata) |
|---|---|---|---|---|
| CodeNet | source | `SBAN/B1/1.CodeNet/cn_source code.json` | JSON array | see source counts below |
| ExeBench | source | `SBAN/B1/2.ExeBench/eb_source_code.json` | JSON array | see source counts below |
| BODMAS | source | `SBAN/M1/SBAN-MA-JUN25/1.BODMAS/b_source_code.json` | JSON array | see source counts below |
| MalwareBazzar | source | `SBAN/M1/SBAN-MA-JUN25/2.MalwareBazzar/m_source_code.json` | JSON array | see source counts below |
| Sorel20m | source | `SBAN/M1/SBAN-MA-JUN25/3.Sorel20m/a_source_code.json` | JSON array | see source counts below |
| Dike | source | `SBAN/M1/SBAN-MA-JUN25/4.Dike/d_source_code.json` | JSON array | see source counts below |
| xLangKode | source | `SBAN/M1/SBAN-MA-JUN25/5.xLangKode/Source Code/sub275/sc_sub275.json` | JSON array | see source counts below |
| xLangKode | source | `SBAN/M1/SBAN-MA-JUN25/5.xLangKode/Source Code/sub300/Dataset3_6jun_AI_output.json` | JSON array | see source counts below |
| CodeNet | nld | `SBAN/B1/1.CodeNet/cn_nld.json` | JSON array | 152853 |
| ExeBench | nld | `SBAN/B1/2.ExeBench/eb_nld.json` | JSON array | 2800000 |
| BODMAS | nld | `SBAN/M1/SBAN-MA-JUN25/1.BODMAS/b_nld.json` | JSON array | 93711 |
| BODMAS | evidence | `SBAN/M1/SBAN-MA-JUN25/1.BODMAS/b_evidance.txt` | JSON object stream | 93719 |
| MalwareBazzar | nld | `SBAN/M1/SBAN-MA-JUN25/2.MalwareBazzar/m_nld.json` | JSON array | 16466 |
| MalwareBazzar | evidence | `SBAN/M1/SBAN-MA-JUN25/2.MalwareBazzar/m_evidance.json` | JSON object stream | 16549 |
| Sorel20m | nld | `SBAN/M1/SBAN-MA-JUN25/3.Sorel20m/a_nld.json` | JSON array | 81584 |
| Sorel20m | evidence | `SBAN/M1/SBAN-MA-JUN25/3.Sorel20m/a_evidance.json` | JSON object stream | 81600 |
| Dike | nld | `SBAN/M1/SBAN-MA-JUN25/4.Dike/d_nld.json` | JSON array | 19214 |
| Dike | evidence | `SBAN/M1/SBAN-MA-JUN25/4.Dike/d_evidance.json` | JSON object stream | 19287 |
| xLangKode | nld | `SBAN/M1/SBAN-MA-JUN25/5.xLangKode/NLD/sub275/nld_sub275v31.json` | JSON array | 278518 |
| xLangKode | nld | `SBAN/M1/SBAN-MA-JUN25/5.xLangKode/NLD/sub300/Dataset3_6jun_AI_output_nld.json` | JSON array | 300383 |
| xLangKode | evidence | `SBAN/M1/SBAN-MA-JUN25/5.xLangKode/Evidence/LLMJudment/Dataset3_6jun_AI_output.json` | JSON array | 538259 |

## Source counts before sampling

| Source | Subset | Raw records | Whitespace-empty |
|---|---|---:|---:|
| CodeNet | default | 152,853 | 16 |
| ExeBench | default | 2,800,000 | 0 |
| BODMAS | default | 93,711 | 0 |
| MalwareBazzar | default | 16,466 | 0 |
| Sorel20m | default | 81,584 | 0 |
| Dike | default | 19,214 | 0 |
| xLangKode | sub275: | 278,518 | 0 |
| xLangKode | sub300: | 300,383 | 0 |

## Verified schema and joins

Source arrays use `ID`, `index`, `source_code`. NLD arrays use `ID`, `index`, `NLD`, often `source_code` (ExeBench NLD has no embedded code). Evidence streams have separate `conclusion`, `reasoning`, `evidence`, `final_label`, `source_code` and `ID` fields. BODMAS evidence is a concatenated JSON object stream despite `.txt`; MalwareBazzar, Sorel20m and Dike evidence are also object streams despite `.json`. The decoder accepts raw control characters in strings (`strict=False`) without repairing structure. xLangKode LLM evidence is a JSON array.

Join on source + subset + ID, stripping only a trailing `.c` from IDs; `.cpp` is retained. Never join by index or order. Source-qualified public IDs are JSON pairs `[source, local_id]`; xLangKode local IDs include `sub275:`/`sub300:`. Duplicate IDs within a component stop ingestion. ExeBench NLD joins are ID-only. If metadata embeds code, require an exact string match to the source code before attaching it; mismatches are retained in `candidate_*` columns and `evidence_source_code`, with join-status flags.

B1 supplies BENIGN and M1 supplies MALICIOUS **source-provenance targets**, not independently adjudicated snippet truth. Generated evidence labels frequently say BENIGN, PARTIALLY MALICIOUS or UNKNOWN; preserve them as `generated_final_label`, never silently overwrite the cohort target.

CodeNet and ExeBench both have NLD. Evidence fields are malware-source-only. xLangKode sub275 lacks per-record LLM evidence; its antivirus scan outputs are aggregate evidence and are not joined by guessed IDs. The unfiltered source/NLD subsets are selected once; filtered alternatives are not pooled. xLangKode sub300 is retained in the original archive but excluded from selection because its inspected code has double-escaped line breaks and missing quotes. No silent code repair was attempted.

## Sample join coverage (revised core candidate)

```csv
source_dataset,rows,nld_present,evidence_present,nld_mismatch,evidence_mismatch
BODMAS,2000,2000,0,0,1018
CodeNet,1997,1919,0,78,0
Dike,1818,1818,1545,0,0
ExeBench,2000,2000,0,0,0
MalwareBazzar,1778,1778,1517,0,0
Sorel20m,2000,2000,0,0,1094
xLangKode,1519,1519,0,0,0
```

The current numeric mapping is BENIGN=0 / MALICIOUS=1 in label; label_name preserves text names. The six agreed columns remain present. xLangKode sub300 is now excluded **before** the 2,000/source cap; sub275 supplies its cohort. Counts are measured after global whitespace-normalized deduplication. Code, NLD and evidence missingness, plus character and lexical-token statistics, are mirrored in data/. Team schema/freeze review remains pending.
