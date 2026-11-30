# Dataset revision from v2 to v3

The first stage capped sampling at 2,000 records per source. Removing 81 empty/comment-only inputs and 807 whitespace-normalized duplicates left 13,112 snippets. The lexical preprocessing audit then found 606 additional duplicate inputs after comments were removed and token sequences compared.

V3 selects one representative per token-sequence hash using seed 42 and the qualified ID. It preserves literal contents, original code and source memberships. Decompiler-name replacement produces three further pairs that are lexically distinct. Each pair stays in one partition. Where prior assignments differ, validation takes precedence over test, followed by training. The resulting sample contains 12,506 rows and has zero crossings for the base and neutralized group hashes.

[Exclusions](../results/data_v3/D_duplicate_exclusions.csv) · [Representative mapping](../results/data_v3/D_id_mapping.csv) · [Checksums and split counts](../results/data_v3/D_repair.json)
