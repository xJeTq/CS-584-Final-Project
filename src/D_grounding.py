import csv
import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

inline = re.compile(r"(?<!\x60)\x60([^\x60\r\n]+)\x60(?!\x60)")
fence = re.compile(r"(?ms)^[ \t]*(?:\x60{3,}|~{3,})[^\n]*\n.*?^[ \t]*(?:\x60{3,}|~{3,})[^\n]*(?:\n|$)")
identifier = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")


def normalize(text):
    return " ".join(text.split())


def present(item, code):
    if identifier.fullmatch(item):
        return re.search(rf"(?<!\w){re.escape(item)}(?!\w)", code) is not None
    return item in code



def evaluate(rows, output_path):
    stats = defaultdict(Counter)
    for row in rows:
        if row["label_name"] != "MALICIOUS":
            continue
        tally = stats[row["source_dataset"]]
        tally["malicious_samples"] += 1
        evidence = (row["evidence"] or "").strip()
        if not evidence:
            continue
        tally["samples_with_evidence"] += 1
        items = {normalize(item) for item in inline.findall(fence.sub("\n", evidence))}
        items.discard("")
        if not items:
            continue
        tally["samples_with_items"] += 1
        tally["evidence_items"] += len(items)
        code = normalize(row["code"])
        tally["matched_items"] += sum(present(item, code) for item in items)

    total = sum(stats.values(), Counter())
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["malicious_samples", "samples_with_evidence", "samples_with_items", "evidence_items", "matched_items"]
    with output_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["source_dataset", *fields, "grounding_rate"])
        for source, tally in [("Overall", total), *sorted(stats.items())]:
            matched, count = tally["matched_items"], tally["evidence_items"]
            rate = f"{matched / count:.8f}" if count else ""
            writer.writerow([source, *(tally[key] for key in fields), rate])
            print(source, *(tally[key] for key in fields), rate)

if __name__ == "__main__":
    import pandas as pd

    parser = argparse.ArgumentParser(description="Measure textual grounding of inline Evidence items.")
    parser.add_argument("sample", nargs="?", type=Path, default=Path("data/sample.parquet"))
    parser.add_argument("--output", type=Path, default=Path("results/D_grounding.csv"))
    args = parser.parse_args()
    columns = ["label_name", "source_dataset", "evidence", "code"]
    data = pd.read_parquet(args.sample, columns=columns)
    evaluate(data.to_dict("records"), args.output)
