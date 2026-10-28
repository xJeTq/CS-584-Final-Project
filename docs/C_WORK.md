# Member C: CodeBERT, Sec. 4.4 and Sec. 6

Branch: `member-c/codebert` (matches `member-a/data-pipeline`, `member-b/lexical-baselines`).
Every file C adds starts with `C_` (code, results, docs) or `c_` (report sections, tables and figures, matching B's `b_`).
All commands run from the repo root and are collected in [`scripts/C_run_all.sh`](../scripts/C_run_all.sh).

## Data: nothing to download

C uses the committed v3 files: `data/sample.parquet` (12,506 rows, all 7 sources),
`data/pilot.parquet` (490 rows) and `data/split_manifest.csv` (9,964 / 1,279 / 1,263).
`src/C_common.py` refuses to run if the manifest hash differs from `data/DATA_VERSION.json`.
Task 1 uses code only. Input is B's comment-free view (`normalize_code`), so B and C see the same text.

## Shared contracts reused (do not re-implement)

| Need | Function |
|---|---|
| Metrics | `src.eval.evaluate_binary` (wrapped by `C_common.flat_metrics`) |
| Comment removal | `src.normalize.normalize_code` |
| B4 neutralization | `src.normalize.normalize_neutralized` |
| B's primary model | `results/B_test_ledger.json` → `char` (chosen on validation before test) |

## Checklist → files

| Item | Command | Outputs |
|---|---|---|
| C1 install | `pip install -r requirements.lock.txt -r requirements-C.txt` | — |
| C1 script | `src/C_train_codebert.py` (args: `--max_length --lr --epochs --batch_size --seed`) | — |
| C1 smoke | `python -m src.C_train_codebert --pilot --smoke` | `results/C_runs/C_smoke/`, `results/C_runs/C_smoke_results.csv` |
| C2 truncation | `python -m src.C_truncation` | `results/C_truncation.csv`, `results/C_token_lengths.csv`, `report/figures/c_token_lengths.png` |
| C3 main run | `python -m src.C_train_codebert --run_name C_main_L512` | `results/C_codebert.csv`, `results/C_runs/C_main_L512/{train_log,env}.json`, predictions, `artifacts/C_models/C_main_L512/best` |
| C4 256 vs 512 | `python -m src.C_train_codebert --run_name C_L256 --max_length 256 --eval_partitions validation` | rows in `results/C_codebert.csv` → `results/C_seqlen.csv` |
| C5 neutralized | `python -m src.C_train_codebert --eval_only --run_name C_main_L512 --view neutralized --eval_partitions test` | neutralized row + predictions |
| C5 tables | `python scripts/C_analyze.py` | `results/C_comparison.csv`, `C_shortcut.csv`, `C_per_source.csv`, `C_disagreements.md` |
| C5 reasons | edit `results/C_disagreements.md` by hand | 3 one-line reasons |
| C6 fallback | `python -m src.C_train_bilstm --run_name C_bilstm_L512` (+ `_L256`) | same files as C3/C4 |
| C7 tables | `python scripts/C_render_report.py` | `report/tables/c_{truncation,seqlen,comparison,shortcut,per_source}.tex` |
| C7 Sec. 3.2 | `report/sections/c_codebert.tex` | fill `[C-FILL]` |
| C7 Sec. 4.2 | `report/sections/c_results.tex` | fill `[C-FILL]` |
| C7 Sec. 4.4 | `report/sections/c_reproducibility.tex` | fill from `results/C_runs/C_main_L512/env.json` |
| C7 Sec. 6 | `report/sections/C_conclusion_draft.tex` → paste into `s6_conclusion.tex` on Nov 5 | after B and D land |

Done check: `grep -rn "C-FILL" report/sections/` returns nothing, and `bash scripts/build_report.sh` compiles.

## Rules C follows

- Test is scored once per (run, view). `results/C_test_ledger.json` refuses repeats, like B's ledger.
- C4's 256-token run is scored on validation only. Smoke runs never touch test.
- Checkpoints go to `artifacts/C_models/` (git-ignored). Commit `results/C_*` and `results/C_runs/` only.
- Never run dataset code. Never pick a model by its test score.

## GPU (decide by Oct 29)

The team machine has no GPU. Free Google Colab (T4) is enough for C3/C4:
Runtime → Change runtime type → T4 GPU, then

```bash
!git clone -b member-c/codebert https://github.com/<org>/CS-584-Final-Project.git && cd CS-584-Final-Project
!pip install -q -r requirements.lock.txt -r requirements-C.txt
!python -m src.C_train_codebert --run_name C_main_L512
```

Afterwards, commit `results/` and the report files from Colab (or download them). Leave `artifacts/` uncommitted.
If neither Colab nor any GPU works by Oct 29, use C6 and tell A to list CodeBERT under Sec. 4.5.

## CONTRIBUTIONS.md rows (add as each item is actually done)

| Date | Member | Actual task | Output | Status |
|---|---|---|---|---|
| YYYY-MM-DD | [name] (Member C) | C1 environment, CodeBERT training script, pilot smoke run | src/C_train_codebert.py, src/C_common.py, tests/test_C_common.py | Smoke run on pilot validation; CI tests pass |
| YYYY-MM-DD | [name] (Member C) | C2 CodeBERT truncation analysis | src/C_truncation.py, results/C_truncation.csv, report/figures/c_token_lengths.png | x.x% of train > 512 tokens |
| YYYY-MM-DD | [name] (Member C) | C3 CodeBERT fine-tuning, max length 512 | results/C_codebert.csv, results/C_runs/C_main_L512/ | Test macro-F1 0.xxxx, scored once |
| YYYY-MM-DD | [name] (Member C) | C4 256 vs 512 sensitivity | results/C_seqlen.csv | Validation only |
| YYYY-MM-DD | [name] (Member C) | C5 comparison, neutralized re-check, disagreements | scripts/C_analyze.py, results/C_comparison.csv, C_shortcut.csv, C_disagreements.md | — |
| YYYY-MM-DD | [name] (Member C) | C7 report sections 3.2, 4.2, 4.4, 6 | report/sections/c_*.tex, report/tables/c_*.tex | — |

## Messages to send

**To A by Oct 29 (C6 decision):** "C compute decision: [GPU = Colab T4 / none → BiLSTM fallback]. CodeBERT runs [go ahead as specified / move to Sec. 4.5 future work]."

**To A by Nov 4 (2-line unfinished list):**
"C done: CodeBERT L512 + L256, truncation, B-vs-C table, neutralized re-check, Sec. 3.2/4.2/4.4.
C unfinished (target date): [e.g. extra seeds, head+tail truncation, lr sweep, Nov 6, or dropped]."
