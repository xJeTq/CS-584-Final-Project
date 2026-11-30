# Final report and course package

- [Final Overleaf PDF](releases/2026-11-30-final/report.pdf) and [matching full project export](releases/2026-11-30-final/source.zip).
- [Shared Overleaf project](https://www.overleaf.com/project/6ad99cc1d54aac6ac80eaf78). The source archive uses the existing sky-blue/apricot figure filenames. Compile cs584_final.tex from the online export. The original main.tex is the preserved midterm.
- [Requirement-by-requirement checks](releases/2026-11-30-final/CHECKS.md).
- [Slides](presentation/slides.pdf) and [suggested speaking roles](presentation/README.md).
- The editable report starts at [main.tex](main.tex). Sections 1–3 cover motivation, formal tasks and implementations. Section 4 reports the v3 cohort, classifiers and verification study. Sections 5–6 cover contributions and conclusions. Supplementary tables are in the appendix.
- [Claim-level decisions](../docs/member_d/gold_claims.csv), [file agreement](../results/D_annotation_agreement.csv) and [final scores](../results/D_verifier_final.csv) are the sources for Task 2. Results for Task 1 use the original saved prediction ledgers.
- Earlier releases preserve the supplied midterm PDF and A's integration draft.

## Build from the repository root

```bash
bash scripts/build_report.sh
(cd report/presentation && tectonic slides.tex)
python scripts/package_final.py
```

The packager produces `dist/CS584-final.zip` with the implementation, tests, required experiment inputs (including both Parquet files, split manifest and original annotation workbooks), predictions, results, report and slides. It also writes a single-file LaTeX entry point at `dist/cs584_final.tex` for the existing Overleaf project. The compact dist/portable-source.zip builds independently with main.tex as its entry point. To rebuild the 12,506-row sample from the upstream 2.09 GB archive, use the checksum and inventory in data/ and the existing download/ingestion scripts. For CodeBERT training, install requirements-C.txt and obtain the pretrained microsoft/codebert-base weights. The submitted predictions allow metric verification without a trained checkpoint.
