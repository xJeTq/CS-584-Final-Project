#!/usr/bin/env bash
set -euo pipefail
cs584_project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export TEXMFVAR="${TMPDIR:-/tmp}/cs584-texmf-var"
mkdir -p "$TEXMFVAR"
cd "$cs584_project_root/report"
if command -v pdflatex >/dev/null 2>&1; then
  pdflatex -interaction=nonstopmode -halt-on-error main.tex
  pdflatex -interaction=nonstopmode -halt-on-error main.tex
elif [[ -n "${TECTONIC_BIN:-}" ]]; then
  "$TECTONIC_BIN" --keep-logs --keep-intermediates --reruns 2 main.tex
elif command -v tectonic >/dev/null 2>&1; then
  tectonic --keep-logs --keep-intermediates --reruns 2 main.tex
else
  echo "Install pdflatex or tectonic, or set TECTONIC_BIN to its executable." >&2
  exit 127
fi
