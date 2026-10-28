#!/usr/bin/env bash
# Member C: every command in checklist order. Run from the repo root, one block at a time.
set -euo pipefail
cd "$(dirname "$0")/.."

# C1  environment + smoke run (Oct 26-29)
pip install -r requirements.lock.txt -r requirements-C.txt
python -c "import torch; print('CUDA:', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"
python -m pytest -q tests/test_C_common.py
python -m src.C_train_codebert --pilot --smoke        # 1 epoch on pilot train, scored on pilot validation only

# C2  truncation analysis (Oct 30-31)
python -m src.C_truncation

# C3  main run (Oct 31-Nov 2). OOM: add --batch_size 4 --grad_accum 2; still OOM: --max_length 256
python -m src.C_train_codebert --run_name C_main_L512

# C4  256 vs 512 (Nov 2-3); validation only, test is never touched for this run
python -m src.C_train_codebert --run_name C_L256 --max_length 256 --eval_partitions validation

# C5  shortcut re-check + comparison (Nov 3-4)
python -m src.C_train_codebert --eval_only --run_name C_main_L512 --view neutralized --eval_partitions test
python scripts/C_analyze.py --main C_main_L512 --short C_L256
python scripts/C_render_report.py
bash scripts/build_report.sh

# C6  fallback ONLY if no GPU by Oct 29 (replaces C3/C4; then use --main C_bilstm_L512 --short C_bilstm_L256)
# python -m src.C_train_bilstm --run_name C_bilstm_L512
# python -m src.C_train_bilstm --run_name C_bilstm_L256 --max_length 256 --eval_partitions validation

# Stretch
# python -m src.C_train_codebert --run_name C_headtail_L512 --truncation head_tail
# for s in 1 2; do python -m src.C_train_codebert --run_name C_main_L512_s$s --seed $s; done
