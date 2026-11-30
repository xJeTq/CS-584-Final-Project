"""Rebuild the explanation review and fixed ten-explanation extraction spot check."""
import json

import pandas as pd

from review_d_annotations import BASE, RESULTS, ROOT, save_csv
from src.D_claim_extraction import extract_claims

# Purposefully chosen matched examples expand coverage of quoted names and literals.
EXTRA = {
    "2023ed82": (2, "Insufficient Evidence", "11", "The Serpent literal reaches an opaque helper. Its comparison behavior is unresolved."),
    "122074b3": (1, "Unsupported", "11-15", "The visible assignments and locale operation provide no redirection of the named system call."),
    "240f1630": (0, "Partially Supported", "4, 6-8", "Two API call expressions appear. The DLL name and helper origin are unverified."),
    "1e3f7f3b": (0, "Partially Supported", "5-9", "The named lookup and indirect call with 60 are visible. Execution depends on two successful lookups."),
}


def main():
    data = pd.read_parquet(ROOT / "data/sample.parquet").set_index("id")
    refs = pd.read_csv(BASE / "gold_claims.csv", keep_default_na=False)
    reviewed, checks = [], []
    for index, (sid, group) in enumerate(refs.groupby("sample_id", sort=False)):
        row = data.loc[sid]
        targets = group.claim.tolist()
        if any(claim not in row.reasoning for claim in targets):
            raise ValueError(f"Claim missing from original reasoning for {sid}")
        reviewed.append(dict(sample_id=sid, source=row.source_dataset, join_status=row.evidence_join_status,
                             claim_or_excerpt=" | ".join(targets), claim_ids=",".join(group.claim_id),
                             assessment=" | ".join(group.label), evidence_lines=" | ".join(group.evidence_lines),
                             review_notes=" ".join(group.notes)))
        if index < 10:
            candidates = extract_claims(row.reasoning)
            missing = [claim for claim in targets if claim not in candidates]
            checks.append(dict(sample_id=sid, fixed_claim_ids=",".join(group.claim_id),
                               target_count=len(targets), recovered=len(targets)-len(missing),
                               candidates=json.dumps(candidates), missing_targets=json.dumps(missing)))
    for prefix, (sentence_index, label, evidence, reason) in EXTRA.items():
        subset = data[(data.source_dataset == "Dike") & data.original_id.str.startswith(prefix)]
        if len(subset) != 1:
            raise ValueError(f"Expected one extra example for {prefix}")
        sid, row = next(subset.iterrows())
        sentences = row.reasoning.split(". ")
        claim = sentences[sentence_index].split("\n")[0].rstrip(".") + "."
        reviewed.append(dict(sample_id=sid, source=row.source_dataset, join_status=row.evidence_join_status,
                             claim_or_excerpt=claim, claim_ids="", assessment=label, evidence_lines=evidence,
                             review_notes=reason))
    for source in ("BODMAS", "Sorel20m"):
        subset = data[(data.source_dataset == source) & data.candidate_reasoning.notna()
                      & data.evidence_source_code.notna()].sort_index().head(2)
        for sid, row in subset.iterrows():
            assert row.evidence_join_status == "code_mismatch" and row.evidence_source_code != row.code
            first_diff = next(i for i, (a,b) in enumerate(zip(row.code.splitlines(),
                                row.evidence_source_code.splitlines()), 1) if a != b)
            reviewed.append(dict(sample_id=sid, source=source, join_status=row.evidence_join_status,
                                 claim_or_excerpt=row.candidate_reasoning[:180], claim_ids="", assessment="Excluded",
                                 evidence_lines="", review_notes=f"Joined ID matches. First differing source line: {first_diff}. Candidate reasoning belongs to a different text version."))
    if len({row["sample_id"] for row in reviewed}) != 24:
        raise ValueError("Expected 24 distinct explanations")
    save_csv(RESULTS / "D_explanation_review.csv", reviewed)
    save_csv(RESULTS / "D_extraction_spotcheck.csv", checks)

if __name__ == "__main__":
    main()
