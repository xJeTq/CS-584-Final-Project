# Claim verification and reference review

Kai's pilot consists of 20 claims over 16 snippets. All four [original submissions](annotations/) contain 20 labels, citations and rationales. A had prior pilot exposure, B was prepared under delegation, C was submitted separately, and D reproduces the pilot. The figures below describe the submitted files. The final scoring reference was adopted under the integration lead's delegated review. D's independence has not been confirmed.

## Outputs

| File | Contents |
|---|---|
| [Rubric](annotation_rubric.md) and [template](claim_annotation.xlsx) | Four support categories and original numbered snippets |
| [Decisions](review_decisions.csv) | Editable claim-level reference, evidence and reasons from the integration review |
| [Reconciliation](reconciliation.csv) | All four original votes, citations and notes next to every review decision |
| [Reviewed CSV](gold_claims.csv) and [workbook](claim_annotation_reconciled.xlsx) | Equivalent 20-row references in claim order |
| [Agreement](../../results/D_annotation_agreement.csv) | 96/120 agreeing pairs, 12/20 unanimous; A/B/D identical, each agrees with C on 12/20 |
| [Reviewed verifier](../../results/D_verifier_final.csv) and [pilot](../../results/D_verifier.csv) | Rule label / rule line hit / retrieval top-three: 4/20, 10/20, 17/20 for reviewed; 4/20, 11/20, 16/20 for pilot |
| [Retrieval diagnostics](../../results/D_retrieval_diagnostics.csv) | First three token-bearing lines hit 8/20; positive-similarity TF-IDF hits 14/20 |
| [Explanation review](../../results/D_explanation_review.csv) | 24 distinct records, including four code-join mismatches and the ambiguous Serpent literal |
| [Extraction spot check](../../results/D_extraction_spotcheck.csv) | 24 candidates from ten explanations; 13/13 preselected claims recovered verbatim |
| [Grounding](../../results/D_grounding.csv) | 4,425 of 6,630 extracted evidence items present |

## Reproduce

From the repository root with the core dependencies installed:

```bash
python scripts/review_d_annotations.py
python scripts/review_d_explanations.py
python src/D_grounding.py data/sample.parquet --output results/D_grounding.csv
```

The annotation script compares the four original labels before reading the reviewed outcome for scoring. Each claim has six pairs. The denominator for unanimity is 20. Citations are compared as sets after expanding ranges, including C's double hyphen. C's spreadsheet trimmed leading padding before the first line number; every numbered code line otherwise matches the template. Eight claims differ in label and thirteen in cited lines, with seven in both sets. The decisions were based on the original code and rubric. Team discussion can use the discrepancy flags, all original rationales, and the final reason on the same row.

The extractor in `src/D_claim_extraction.py` retains candidate sentences using operation keywords and inline code. The review covers 16 original snippets, four purposively chosen Dike examples, and two joined-code mismatches per source for BODMAS and Sorel20m. The predefined claims are a partial inventory, so additional candidate sentences have no exhaustive precision reference.

## Reference status

The integration lead delegated the final review on November 30. The 20 code-reviewed decisions are frozen in the gold CSV and reconciled workbook and are the reference for the final verifier CSV. A group discussion and independent provenance for the D pilot are unconfirmed. Later team revisions should preserve this version and identify any changed judgments.
