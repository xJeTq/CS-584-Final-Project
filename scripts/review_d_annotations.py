"""Compare original workbooks and score the code-reviewed reference."""
import csv
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from openpyxl import load_workbook
from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.D_verifier import WORD, evaluate

BASE = ROOT / "docs/member_d"
RESULTS = ROOT / "results"
LABELS = {"Supported", "Partially Supported", "Unsupported", "Insufficient Evidence"}


def load_claims(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        return [row for row in book["Claims"].iter_rows(min_row=3, max_col=8, values_only=True) if row[0]]
    finally:
        book.close()


def lines(value, size):
    """Normalize Excel integers, typographic dashes and C's double hyphen."""
    result = set()
    for term in str(value or "").strip().split(","):
        if not term.strip():
            continue
        match = re.fullmatch(r"\s*(\d+)(?:\s*(?:--?|[–—])\s*(\d+))?\s*", term)
        if not match:
            raise ValueError(f"Invalid citation: {term}")
        start, end = int(match[1]), int(match[2] or match[1])
        if not 1 <= start <= end <= size:
            raise ValueError(f"Out-of-range citation: {term}")
        result.update(range(start, end + 1))
    return result


def save_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    template_path = BASE / "claim_annotation.xlsx"
    template = load_claims(template_path)
    ids = [row[0] for row in template]
    if ids != [f"D{i:02d}" for i in range(1, 21)]:
        raise ValueError("Unexpected claim set in template")
    with (BASE / "review_decisions.csv").open() as stream:
        decisions = list(csv.DictReader(stream))
    if [entry["claim_id"] for entry in decisions] != ids:
        raise ValueError("Review decisions must match the complete ordered template")
    submissions = {}
    for member in "ABCD":
        rows = load_claims(BASE / f"annotations/{member}/claim_annotation_{member}.xlsx")
        if len(rows) != len(template):
            raise ValueError(f"Missing or extra rows for {member}")
        for row, ref in zip(rows, template):
            # Some editors trim padding before the first line number.
            if row[:4] != ref[:4] or row[4].lstrip(" ") != ref[4].lstrip(" "):
                raise ValueError(f"Changed source for {member} {row[0]}")
            if row[5] not in LABELS or not str(row[7] or "").strip():
                raise ValueError(f"Incomplete annotation for {member} {row[0]}")
            lines(row[6], len(ref[4].splitlines()))
        submissions[member] = rows

    book = load_workbook(template_path)
    sheet = book["Claims"]
    counts = Counter()
    pairs = list(combinations(submissions, 2))
    log, reference = [], []
    for index, (row, decision) in enumerate(zip(template, decisions)):
        size = len(row[4].splitlines())
        label, evidence, reason = (decision[k] for k in ("label", "evidence_lines", "notes"))
        if label not in LABELS or not reason.strip():
            raise ValueError(f"Incomplete review decision for {row[0]}")
        lines(evidence, size)
        original = {member: rows[index][5:8] for member, rows in submissions.items()}
        record = {"claim_id": row[0]}
        for member, (choice, cited, note) in original.items():
            record.update({f"{member}_label": choice, f"{member}_evidence": cited, f"{member}_notes": note})
        for a, b in pairs:
            counts[a + b] += original[a][0] == original[b][0]
        unanimous = len({v[0] for v in original.values()}) == 1
        same_lines = len({frozenset(lines(v[1], size)) for v in original.values()}) == 1
        counts["unanimous"] += unanimous
        record.update(label_disagreement=int(not unanimous), evidence_disagreement=int(not same_lines),
                      reviewed_label=label, reviewed_evidence=evidence, resolution_notes=reason)
        log.append(record)
        reference.append(dict(zip(("claim_id", "sample_id", "source", "claim", "code",
                                   "label", "evidence_lines", "notes"), (*row[:5], label, evidence, reason))))
        for column, value in enumerate((label, evidence, reason), 6):
            sheet.cell(index + 3, column, value)
    n = len(template)
    metrics = [("pairwise_all_files", sum(counts[a+b] for a,b in pairs), n * len(pairs)),
               ("unanimous_all_files", counts["unanimous"], n)]
    metrics.extend((a+b, counts[a+b], n) for a,b in pairs)
    save_csv(RESULTS / "D_annotation_agreement.csv", [
        dict(metric=name, numerator=num, denominator=den, value=num / den) for name,num,den in metrics])
    save_csv(BASE / "reconciliation.csv", log)
    save_csv(BASE / "gold_claims.csv", reference)
    path = BASE / "claim_annotation_reconciled.xlsx"
    book.save(path)
    book.close()
    if [tuple(r.values()) for r in reference] != load_claims(path):
        raise ValueError("CSV/workbook round trip mismatch")
    score_path = RESULTS / "D_verifier_final.csv"
    evaluate(path, score_path)
    with score_path.open(encoding="utf-8-sig") as stream:
        scores = list(csv.DictReader(stream))
    diagnostics = []
    for ref, score in zip(reference, scores):
        code = ref["code"].splitlines()
        cited = lines(ref["evidence_lines"], len(code))
        first = [i for i, line in enumerate(code, 1) if WORD.search(line.split(" | ", 1)[1])][:3]
        ranked = [int(i) for i in score["tfidf_top3_lines"].split(",")]
        weights = [float(s) for s in score["tfidf_top3_scores"].split(",")]
        diagnostics.append(dict(claim_id=ref["claim_id"], first_three=", ".join(map(str, first)),
                                first_three_hit=int(bool(cited.intersection(first))),
                                all_scores_zero=int(max(weights) == 0),
                                positive_score_hit=int(any(i in cited and s > 0 for i, s in zip(ranked, weights)))))
    save_csv(RESULTS / "D_retrieval_diagnostics.csv", diagnostics)
    gold = [row["reference_label"] for row in scores]
    predicted = [row["rule_label"] for row in scores]
    summary = dict(claims=n, snippets=len({row["sample_id"] for row in reference}),
                   rule_accuracy=sum(a == b for a, b in zip(gold, predicted)) / n,
                   rule_macro_f1=f1_score(gold, predicted, labels=sorted(LABELS), average="macro", zero_division=0))
    save_csv(RESULTS / "D_verification_summary.csv", [summary])


if __name__ == "__main__":
    main()
