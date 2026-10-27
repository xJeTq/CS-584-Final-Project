# Course report and B6 integration

`main.tex` assembles the course report; `main.pdf` is the compiled output.
B's completed experiments use model-input-v3 and the existing final CSVs.

| File | Content / ownership |
|---|---|
| `sections/s1_intro.tex` | Background and verified related work |
| `sections/s2_formulation.tex` | Section 2.1 final metric, classifier and class-weight choice; Task 2 remains separate |
| `sections/b_lexical.tex` | B's actual preprocessing, TF-IDF, grouped CV and LR settings |
| `sections/b_results.tex` | B's performance, sensitivity, shortcut, coefficients and five error cases |
| `sections/bc_results.tex` | B/C integration wrapper |
| `sections/c_results.tex` | Dedicated C result insertion point |
| `sections/c_codebert.tex`, `c_reproducibility.tex` | Existing C material, preserved |
| `references.tex` | Verified SBAN, CodeBERT, GraphCodeBERT, fact-verification and shortcut references |
| `tables/` | CSV-generated model/class/CV/source/error/feature and current-data tables |
| `figures/b_sensitivity.png` | Report-sized sensitivity plot from completed CV |
| `B6_validation.json` | Build, reference, artifact and preserved-C checks |

Shared abstract, conclusion, management status and data summaries are synchronized
with B's completed results and v3 counts. C/D's remaining model/verifier content
retains separate insertion points.

From the repository root:

```bash
python scripts/render_b_report.py
bash scripts/build_report.sh
```

The builder supports pdflatex or tectonic. For a non-PATH installation, set
`TECTONIC_BIN=/absolute/path/to/tectonic`; `TECTONIC_CACHE_DIR` may select a writable
cache. Table generation and compilation never train or evaluate a model.
