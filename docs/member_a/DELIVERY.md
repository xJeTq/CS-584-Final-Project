# Anthony (A): completed integration handoff

This work starts from main commit `0ff2b17059ff7232b1ad759652a5a22d1eab0646`. It does not retrain models, change the evaluated v3 data, rescore models on test, or modify B/C/D's annotation submissions.

## Delivered

- All 20 claim rows in A's workbook have an **reference-exposed review** with a support label, valid original evidence-line references, and an individual rationale. Columns A–E are unchanged and every numbered snippet matches the v3 source. The banner and `annotations/A/provenance.json` explicitly disclose prior pilot exposure and reject any claim of independent annotation. No reconciled gold file is fabricated.
- Updated A-owned future-work and management sections: current names/workstreams, completed B/C experiments, remaining verification tasks, explicit LLM/NLI/kappa decisions and working final milestones. The December 14 deadline comes from the supplied midterm, not independently obtained final instructions.
- Cross-review of the C/D report: correct the statement that B/C AUROCs are identical; distinguish measured equality on this split from general equivalence; avoid claiming an external-call stub has no behavior. Data and prediction CSVs are unchanged. Table spacing fixes the two overflowing C tables without changing values.
- Read-only metric and schema checks in `scripts/check_a_handoff.py`; regression tests for unchanged claim/code inputs, valid line numbers, reference-exposure provenance, and saved B/C metrics.
- A reproducible repository working report and matching source/PDF release. It is labeled an **integration working draft**, not the live Overleaf project or a submitted final report.
- The exact user-supplied midterm PDF is archived separately. Its matching Overleaf source export was not supplied, so that archive is explicitly incomplete rather than paired with unrelated source.
- Prepared a team-ready handoff and status table; no external message or meeting is claimed.

## Verification commands

```bash
python -m pytest -q
python scripts/validate_data.py
python scripts/check_a_handoff.py
bash scripts/build_report.sh
```

The A checker reads saved probabilities and recomputes metrics. It does not load a checkpoint or perform model inference. Full checkpoint/model reconstruction remains dependent on the team retaining its ignored trained-model files.

## Still requires actual team or external action

- Under the original four-independent-rater protocol, A's annotation review is **not eligible**. Do not count copied, reviewed or reference-exposed labels as blinded independent responses. The team must either obtain genuinely independent ratings or explicitly disclose and justify a changed protocol. C's file remains blank; B has 20 populated entries; D's reference independence is unresolved.
- D/team agreement, reconciliation, frozen gold, final verifier evaluation and remaining D documentation.
- Team acceptance of the evaluated data snapshot, contribution confirmation and final cross-member proofreading. Do not retroactively invent a pre-test meeting or freeze.
- Actual live Overleaf incorporation/export and final submission/presentation. The repository has no authenticated Overleaf editing connection. The source/PDF draft package makes incorporation concrete without claiming external edits occurred.
- Instructor final-specific rules, checkpoint accessibility and final deadline confirmation remain necessary before certifying the entire project as submission-complete.

A's delegated repository preparation/integration and submission are finalized. No personal review of this output is requested from Anthony. This is not a claim of an independent Anthony rating, unanimous team approval, full-project completion, or a guaranteed grade.

## Finalization under explicit delegation

The project owner explicitly delegated final technical decisions without personal review. The 20 judgments are now a final delegated reference-exposed submission, not a review draft. Their prior pilot exposure is unchanged. This status does not resolve the original independent-rater requirement, supply a final course rubric, or establish a guaranteed grade. A technical acceptance record is in TECHNICAL_ACCEPTANCE.json; it is explicitly separate from team-wide agreement.
