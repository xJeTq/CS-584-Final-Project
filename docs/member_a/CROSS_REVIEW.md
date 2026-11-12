# Assisted cross-review of C/D report material

Reviewed the supplied midterm PDF and current main's source against v3 data and saved probabilities. This is an assisted repository review, not proof that another human has completed independent proofreading.

Verified: B/C primary-model classification metrics match their saved predictions; both have two errors, with different error identities. Their AUROCs differ despite equal accuracy/macro-F1. D's pilot totals are 4/20 rule labels, 11/20 rule line hits and 16/20 retrieval hits. Grounding recalculates to 4,425/6,630. The report correctly describes the latter as literal presence, not reasoning correctness.

Editorial fixes in the working draft: distinguish AUROCs, qualify generalization/equivalence conclusions, clarify external-call uncertainty, update management/future work and repair table overflow.

Open scientific/team items: D's scores use one pilot reference, not reconciled gold; five retrieval cases have zero similarity throughout, one of which counts as a top-three hit, so add a simple tie/zero-score baseline when interpreting retrieval. D's ambiguous-string case, explanation-review and extractor spot-check logs remain outstanding. B's retrained neutralization and C's fixed-checkpoint neutralization are different protocols; the report should retain that caveat. Source-held-out model evaluation remains a useful optional extension.

Existing C result metadata records `best_epoch=0.08` on the neutralized evaluation row. This is inconsistent with the main training best epoch and likely reflects readback of mixed training/evaluation log rows. Preserve the scores and ask C to correct the provenance metadata without repeating test inference; no C result CSV was changed here.
