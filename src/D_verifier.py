"""Run claim verification on the annotated pilot workbook."""
import argparse
import csv
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import load_workbook

CODE_TOKEN = re.compile(
    r"//[^\r\n]*|/\*[\s\S]*?(?:\*/|\Z)|"
    r'''"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*'|'''
    r"[A-Za-z_][A-Za-z_0-9]*"
)
WORD = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|\d+")


def match_identifiers(claim, lines):
    """Score the presence of explicit, backticked identifiers in code."""
    identifiers = {
        span.rsplit("::", 1)[-1]
        for span in re.findall(r"\x60([A-Za-z_]\w*(?:::[A-Za-z_]\w*)*)\x60", claim)
    }
    locations = defaultdict(set)
    line_number = 1
    cursor = 0
    code = "\n".join(lines)
    for match in CODE_TOKEN.finditer(code):
        line_number += code.count("\n", cursor, match.start())
        token = match.group()
        if token in identifiers:
            locations[token].add(line_number)
        line_number += token.count("\n")
        cursor = match.end()
    found = len(locations)
    if not identifiers:
        label = "Insufficient Evidence"
    elif found == len(identifiers):
        label = "Supported"
    elif found:
        label = "Partially Supported"
    else:
        label = "Unsupported"
    return label, sorted(set().union(*locations.values()))


def retrieve_lines(claim, lines):
    """Fit smoothed unigram TF-IDF on the snippet's nonempty tokenized lines."""
    documents = [
        (number, counts)
        for number, line in enumerate(lines, 1)
        if (counts := Counter(WORD.findall(line.lower())))
    ]
    document_frequency = Counter(token for _, counts in documents for token in counts)
    idf = {
        token: math.log((1 + len(documents)) / (1 + frequency)) + 1
        for token, frequency in document_frequency.items()
    }

    def vector(counts):
        weights = {token: count * idf[token] for token, count in counts.items() if token in idf}
        norm = math.sqrt(sum(value * value for value in weights.values()))
        return {token: value / norm for token, value in weights.items()}

    query = vector(Counter(WORD.findall(claim.lower())))
    ranked = []
    for number, counts in documents:
        similarity = sum(query.get(token, 0) * weight for token, weight in vector(counts).items())
        ranked.append((number, similarity))
    return sorted(ranked, key=lambda candidate: (-candidate[1], candidate[0]))[:3]


def evidence_numbers(text):
    numbers = set()
    for start, end in re.findall(r"(\d+)(?:\s*[-–—]\s*(\d+))?", str(text or "")):
        numbers.update(range(int(start), int(end or start) + 1))
    return numbers


def evaluate(workbook_path, output_path):
    workbook = load_workbook(workbook_path, read_only=True)
    try:
        rows = list(workbook["Claims"].iter_rows(min_row=3, max_col=8, values_only=True))
    finally:
        workbook.close()
    results = []
    for claim_id, sample_id, source, claim, code, reference, evidence, _ in rows:
        if claim_id is None:
            continue
        if not reference:
            raise ValueError(f"{claim_id} has no reference label")
        lines = [line.split(" | ", 1)[1] for line in code.split("\n")]
        label, matches = match_identifiers(claim, lines)
        candidates = retrieve_lines(claim, lines)
        reference_lines = evidence_numbers(evidence)
        results.append({
            "claim_id": claim_id,
            "sample_id": sample_id,
            "source": source,
            "claim": claim,
            "reference_label": reference,
            "reference_evidence_lines": evidence,
            "rule_label": label,
            "rule_lines": ", ".join(map(str, matches)),
            "rule_label_correct": int(label == reference),
            "rule_evidence_hit": int(bool(reference_lines.intersection(matches))) if reference_lines else "",
            "tfidf_top3_lines": ", ".join(str(number) for number, _ in candidates),
            "tfidf_top3_scores": ", ".join(f"{score:.6f}" for _, score in candidates),
            "tfidf_top3_evidence_hit": int(any(number in reference_lines for number, _ in candidates))
            if reference_lines else "",
        })
    if not results:
        raise ValueError("No claims found in the workbook")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    for field in ("rule_label_correct", "rule_evidence_hit", "tfidf_top3_evidence_hit"):
        scores = [row[field] for row in results if row[field] != ""]
        print(f"{field}: {sum(scores)}/{len(scores)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/D_verifier.csv"))
    args = parser.parse_args()
    evaluate(args.workbook, args.output)
