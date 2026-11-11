# Report editing and release snapshots

## Current editing location

Edit and compile the current report in
[Overleaf: CS 584 - Midterm Project](https://www.overleaf.com/project/6ad99cc1d54aac6ac80eaf78).
This is the shared editing version for A-D. Daily prose and layout changes do not
need a second edit in this repository.

The existing `report/main.tex`, section files and figures are an earlier repository
working version. They contain B/C results and D's pilot additions, but have not
received all later Overleaf edits or its file organization and updated colors.
The checked-in `report/main.pdf` is older still: it was last updated with B6.
Use Overleaf's compiled PDF for the current report.

## What remains in Git

Keep code, data manifests, result CSVs, and annotation files in their repository
locations. At each submitted midterm/final milestone, save a matched pair exported
from the same Overleaf version:

```text
report/releases/YYYY-MM-DD-midterm/  # or YYYY-MM-DD-final/
  source.zip
  report.pdf
  README.md
```

The release README records the Overleaf project URL, export date, report stage,
and the Git commit containing the experiments cited in that report. Compile and
download the PDF, then download the project source ZIP without making intervening
edits. Check the title, figures and cited results, then commit both exports with
the release README. If that report is revised, create a new dated snapshot.
The `releases/` directories are created when exporting an actual milestone.

This keeps a reproducible submission record without maintaining two live reports.
Existing historical files remain available for comparison; the latest release
snapshot is the submitted version, while Overleaf is the ongoing editing version.

## Historical repository layout and build tools

| File | Content / ownership |
|---|---|
| `sections/s1_intro.tex` | Background and verified related work |
| `sections/s2_formulation.tex` | Section 2.1 final metric, classifier and class-weight choice; Task 2 remains separate |
| `sections/b_lexical.tex` | B's actual preprocessing, TF-IDF, grouped CV and LR settings |
| `sections/b_results.tex` | B's performance, sensitivity, shortcut, coefficients and five error cases |
| `sections/bc_results.tex` | B/C integration wrapper |
| `sections/c_results.tex` | C's classification comparison and analyses |
| `sections/c_codebert.tex`, `c_reproducibility.tex` | C's method and reproducibility details |
| `sections/d_verification.tex`, `d_results.tex`, `d_grounding.tex` | D's pilot method, verification and evidence-presence results |
| `references.tex` | Verified SBAN, CodeBERT, GraphCodeBERT, fact-verification and shortcut references |
| `tables/` | CSV-generated model/class/CV/source/error/feature and current-data tables |
| `figures/b_sensitivity.png` | Report-sized sensitivity plot from completed CV |
| `B6_validation.json` | Build, reference, artifact and preserved-C checks |

To rebuild the historical repository source from the repository root:

```bash
python scripts/render_b_report.py
bash scripts/build_report.sh
```

The builder supports pdflatex or tectonic. For a non-PATH installation, set
`TECTONIC_BIN=/absolute/path/to/tectonic`; `TECTONIC_CACHE_DIR` may select a writable
cache. Table generation and compilation never train or evaluate a model.
These commands do not synchronize with Overleaf or create a release snapshot.
