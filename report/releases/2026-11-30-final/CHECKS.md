# Release checks

| Requirement | Verification |
|---|---|
| Project template and length | NeurIPS template; main text pp. 1–9, references p. 10, supplementary tables pp. 11–14. No project timeline in the report. |
| Problem, related work, methods and conclusions | Two formal tasks, five references including the SBAN dataset URL, model settings, source-cohort evaluation, interpretation, limitations and future directions. |
| Dataset and reproducibility | v3 sample, pilot, split manifest and annotation inputs in the course archive. Rechecked dataset fingerprints and grouped partitions with the supplied validator. |
| Classifier results | Recomputed B/C metrics from the saved prediction IDs and probabilities. Original test ledgers preserved. Local B frozen-model audit passed. |
| Verification results | Matched all four workbooks to 20 ordered template claims, checked original code and citation bounds; reproduced all final D CSV rows from the extracted course package. Grounding rerun matches every saved CSV field. |
| Reference status | Delegated code review adopted as the final reference. The file comparison describes 80 original ratings. A had pilot exposure, B was prepared under delegation, D is the pilot; independent provenance for D is unconfirmed. |
| Rendering | Modular and standalone sources compile locally. The shared Overleaf project compiled cs584_final.tex to 14 pages; its downloaded project contains the exact uploaded TeX. The eight-slide deck compiles. Visual review of report and presentation, with no unresolved citations or overflowing boxes in the compiler logs. |
| Implementation handoff | Core environment dependency check passed. Repository and extracted course package each passed all 40 existing tests. The raw upstream archive can be obtained via the supplied downloader and verified by SHA-256. |
| Team actions | Speaking roles provided for rehearsal. Personal cross-review, a team rehearsal, GitHub push and course portal submission are separate from these technical checks. |
