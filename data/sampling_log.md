# Revised sampling and cleaning — October 26, 2026
The revised core outline supersedes the earlier 3k/source candidate. Its original code commit and data are recoverable in Git history and `/workspace/datasets/member-a-v1/`.

Full archive source scan: 3,742,729 records; 16 whitespace-empty rows dropped before the cap. xLangKode sub300 is scanned but excluded before selection due to its observed damaged code representation; sub275 provides its full sample. Filtered alternates are not pooled.

Seed 42; SHA-256 priority of seed and source-qualified ID selects at most 2,000/source. The selected pool is 14,000 rows; 81 comment-only/empty rows are dropped. From 13,919 eligible rows, strip Unicode whitespace (comments retained), SHA-256 hash, and globally drop 807 redundant rows. Choose the representative by seeded priority and ID; IDs and source memberships remain auditable in A_duplicate_exclusions.csv and source_memberships. The normalization also removes whitespace in literals, so it is not semantic equivalence. Per-source duplicate counts are in A_duplicates_per_source.csv; global minus within-source counts measures additional cross-source redundancy.

Final sample: 13,112 rows, all hash-unique. Pilot: 490 rows, 70/source. The label column is numeric (BENIGN=0, MALICIOUS=1); label_name preserves class names. Generated explanation labels are a separate field.

Main split stratifies deduplicated rows by target, with seed 42 and approximately 80/10/10 (integer rounding): {'train': 10489, 'test': 1312, 'validation': 1311}. Stretch source-held-out split holds out ExeBench and Dike, including original source memberships of removed duplicates: {'train': 8244, 'test': 3837, 'validation': 1031}. Code hashes do not cross either split. Comment-varying/semantic near duplicates are outside this whitespace-only protocol and remain a documented risk.

Status: versioned candidate ready for team review, not a claimed meeting or freeze. Manifest SHA-256: `ec92f7f78de0ff1fcaa33030f0e030073c2c73e99dceac222544e2b5c32630ca`. Every attached metadata field obeys the exact embedded-code policy in inventory.md. Raw/code-mismatch candidates are preserved, not silently relabeled. All summaries and figures are regenerated from the deduplicated sample.
