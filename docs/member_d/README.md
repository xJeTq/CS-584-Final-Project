# Member D: verification and team annotation

Owner: Kai Wei (D). All four members contribute independent annotations.

## Existing work

| File | Purpose / status |
|---|---|
| [annotation_rubric.md](annotation_rubric.md) | Four labels, decision rules, examples, and evidence-line instructions |
| [claim_annotation.xlsx](claim_annotation.xlsx) | Shared blank template: 20 claims (D01-D20), 16 code snippets, two sources |
| [Original pilot reference](claim_annotation_codex.xlsx) | Original single pilot reference used for the existing pilot scores; copied unchanged into D's submission path |
| [D_verifier.py](../../src/D_verifier.py) | Rule-based support labels and evidence lines; TF-IDF top-three line retrieval |
| [D_grounding.py](../../src/D_grounding.py) | Literal presence of extracted inline Evidence items, overall and by source |
| [D_verifier.csv](../../results/D_verifier.csv) | Pilot: label agreement 4/20; rule evidence hits 11/20; retrieval hits 16/20 |
| [D_grounding.csv](../../results/D_grounding.csv) | 4,425 matching items out of 6,630 extracted items (66.74%) |

The next task is independent team annotation and evaluation on reconciled labels.
D's submission file now contains the existing pilot reference. Its authorship and
independent-annotation status are awaiting Kai's confirmation. If it is Kai's
original independent annotation, retain it as D's submission; otherwise use the
blank template for an independent submission and keep the pilot reference separate.
Reviewing or copying an existing reference does not create a new independent rating.
During independent annotation, use the blank workbook and rubric, without consulting the annotation review,
pilot labels or other submissions.

## Where each person works

A's finalized file contains all 20 judgments, with preparation conditions in provenance.json. Prior reference exposure is recorded; no automatic eligibility judgment is made. B's file has 20 populated entries. C's file remains a blank copy of the shared template. D's file is populated from
the existing pilot reference, including labels, evidence lines and notes.
Each submission covers **all 20 claims** and uses its own path below.

| Role / member | Download, edit and submit this file | Suggested branch |
|---|---|---|
| A / Anthony Curcio-Petraccoro | [annotations/A/claim_annotation_A.xlsx](annotations/A/claim_annotation_A.xlsx) | `member-a/d-annotations` |
| B / Haowei Yuan | [annotations/B/claim_annotation_B.xlsx](annotations/B/claim_annotation_B.xlsx) | `member-b/d-annotations` |
| C / Sheerin Raina | [annotations/C/claim_annotation_C.xlsx](annotations/C/claim_annotation_C.xlsx) | `member-c/d-annotations` |
| D / Kai Wei | [annotations/D/claim_annotation_D.xlsx](annotations/D/claim_annotation_D.xlsx) | `member-d/d-annotations` |

Current status: A has 20 finalized entries (reference exposure disclosed), B has 20 populated entries, C awaits submission; D has 20 populated rows with
independent-annotation provenance awaiting confirmation. Leave the shared template
unchanged. Preserve each person's submitted file after reconciliation; record the
agreed answers separately.

## What to annotate

1. Read [the rubric](annotation_rubric.md) before starting.
2. Open your workbook in Excel, LibreOffice, or another editor that preserves XLSX.
   Use the `Claims` sheet. Row 2 is the header; rows 3-22 are the 20 claims.
3. Read column D (`Claim`) alongside column E (`Original code (numbered)`).
   Judge the stated operation from the visible code. The source's malware label
   is not the answer to whether a particular claim is supported.
4. Fill only columns F-H:

| Column | Required entry |
|---|---|
| F: Label | Exactly one of `Supported`, `Partially Supported`, `Unsupported`, `Insufficient Evidence` |
| G: Evidence lines | Original one-based code-line numbers, e.g. `4, 7-9`. Cite the smallest relevant set. For missing context, cite the boundary such as the external call. If no relevant line exists, leave blank and explain in Notes. |
| H: Notes | A short reason: what the visible code establishes, contradicts, or leaves unresolved. For partial support, identify both parts. |

Keep columns A-E, claim order, line numbering, sheet name, and file name unchanged.
Comments or a string's presence can establish text presence; claims about behavior
require examining its executable use. An external call does not establish the
implementation of the missing function. Read the snippets as text; do not run them.

Before submitting, check that all 20 labels are filled, every row has a reason,
and every cited line exists in its own snippet. Save as `.xlsx` and reopen the file
to confirm your entries were retained. No model training or code execution is
needed for this task.

## Pull, annotate, and upload

Run from the repository root with your current changes already saved. Example for
**A**; B/C/D replace both variable values using the table above. Create the branch
once; on later visits switch to that existing branch.

```bash
git switch main
git pull --ff-only origin main
ANNOTATOR=A
ANNOTATION_BRANCH=member-a/d-annotations
git switch -c "$ANNOTATION_BRANCH"
```

Open `docs/member_d/annotations/A/claim_annotation_A.xlsx` (or your B/C/D path),
complete the independent annotation, and close the spreadsheet editor. Then:

```bash
git add "docs/member_d/annotations/$ANNOTATOR/claim_annotation_$ANNOTATOR.xlsx"
git diff --cached --stat
git commit -m "Complete member $ANNOTATOR independent claim annotations"
git push -u origin "$ANNOTATION_BRANCH"
```

Open a pull request from that branch into `main`, identifying the member and that
20 claims are complete. Finish your own annotations before reviewing anyone else's
workbook or PR. D collects the four submissions and merges the separate file changes
after independent annotation is complete. For an update on an existing branch,
use `git switch "$ANNOTATION_BRANCH"` rather than creating it again.

Alternatively, download your workbook through GitHub, edit it locally, and use
**Add file → Upload files** in your own `annotations/A`, `B`, `C`, or `D` folder.
Keep the exact filename and propose the replacement on a branch with a pull request.

## D's collection and reconciliation task

1. Confirm D's reference provenance as described above before treating it as one
   of the four independent ratings. Collect A-D's 20-row submissions and check that their claim IDs and columns A-E
   match the shared template. Resolve missing labels, invalid line references, and
   accidental edits with the corresponding annotator before scoring agreement.
2. Compute raw agreement **before discussion**, using the original label choices.
   Report pairwise agreement: agreeing label pairs divided by 120 (20 claims times
   six annotator pairs). Also report the proportion of claims with unanimous labels
   out of 20. Keep these definitions alongside the counts. Evidence-line differences
   are reviewed separately; these agreement scores concern support labels.
3. Discuss every label or evidence disagreement with the team. Keep original answers,
   the final label/lines, and the reason for the resolution. A majority vote alone
   does not replace checking the code and rubric.
4. Save the agreed references as `docs/member_d/gold_claims.csv` with columns
   `claim_id,sample_id,source,claim,code,label,evidence_lines,notes`. Code is the
   same original numbered snippet; preserve the exact claims and IDs.
5. Also save `docs/member_d/claim_annotation_reconciled.xlsx` in the template's
   existing layout, with the same agreed values. The current verifier reads XLSX,
   so keep this workbook and `gold_claims.csv` consistent by claim ID.
6. Save `results/D_annotation_agreement.csv` (metric, numerator, denominator, value)
   and `docs/member_d/reconciliation.csv` (claim ID, each original label/evidence,
   agreed label/evidence, and resolution notes).
7. Re-evaluate using the reconciled workbook, keeping pilot results separate:

```bash
python src/D_verifier.py docs/member_d/claim_annotation_reconciled.xlsx \
  --output results/D_verifier_final.csv
```

The rule baseline yields support-label accuracy and evidence hits. TF-IDF yields
top-three evidence hits; it does not predict a support label. Report each metric's
actual denominator. Include the agreement results, final verifier comparison, and
3-4 reconciled cases in Overleaf. The output paths in this section are planned
deliverables and are created after the four submissions are complete.

## Remaining plan

1. **A:** all 20 entries are submitted; retain the recorded preparation conditions. **C:** complete the outstanding submission. Independent annotation is not synonymous with complete reference blinding. **B:** retain the original populated submission. **D:** confirm the
   populated reference's authorship and independence, or submit an independent
   annotation from the blank template.
2. **D + A-D:** calculate agreement, reconcile differences, freeze the gold references,
   and run final verification evaluation.
3. **D:** add the 20-30-sample explanation-review/mismatch log, implement the planned
   sentence/keyword claim extraction and document a ten-explanation spot check.
   Include an ambiguous-string case alongside direct support, an external call,
   and an unobservable behavior in the final case analysis.
4. **D:** update Task 2 methods/results and the shared abstract/conclusion in Overleaf
   with the final scores and annotation process. Add the completed work to
   `CONTRIBUTIONS.md`.
5. **A coordinates, all members review:** compile the final report, export a matching
   source/PDF release snapshot, verify the code handoff, and prepare the presentation.

Optional after the core tasks: an NLI verifier and a multi-rater agreement statistic.
Raw label agreement and the reconciled-reference evaluation are the core deliverables.
