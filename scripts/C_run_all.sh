#!/usr/bin/env bash
# Run in a fresh experiment directory with the core and CodeBERT dependencies installed.
set -euo pipefail
cd "$(dirname "$0")/.."
python -m src.C_truncation
python -m src.C_train_codebert --run_name C_main_L512
python -m src.C_train_codebert --run_name C_L256 --max_length 256 --eval_partitions validation
python -m src.C_train_codebert --eval_only --run_name C_main_L512 --view neutralized --eval_partitions test
python scripts/C_analyze.py
