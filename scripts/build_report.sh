#!/usr/bin/env bash
set -euo pipefail
cs584_project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export TEXMFVAR="${TMPDIR:-/tmp}/cs584-texmf-var"
mkdir -p "$TEXMFVAR"
cd "$cs584_project_root/report"
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
