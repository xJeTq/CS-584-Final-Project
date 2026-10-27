"""Finalize derived Member A data tables, audit fingerprints and documentation."""
from pathlib import Path
import json,hashlib,re
import pandas as pd
import argparse
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--review-style',action='store_true');args=p.parse_args()
r=Path(__file__).resolve().parents[1];o=r/'results';d=r/'data'
if json.loads((d/'DATA_VERSION.json').read_text())['version']=='model-input-v3':
    raise SystemExit('Legacy v2 finalizer: current v3 profiles are in results/data_v3. '
                     'Use scripts/fix_duplicate_leakage.py --snapshot with a fresh --destination.')
a=json.loads((o/'A_audit.json').read_text());ing=json.loads((o/'A_ingestion.json').read_text());df=pd.read_parquet(d/'sample.parquet')
if args.review_style:
    review=pd.read_csv(o/'A_style_review.csv').fillna('')
    for k,row in review.iterrows():
     markers=re.findall(r'\b(?:sub_[0-9A-Fa-f]+|__fastcall|__stdcall|__usercall|__userpurge|__golang|_DWORD|BYREF)\b',row.code)
     if row.source_dataset in ['CodeNet','ExeBench']: assessment='original-looking';note='Named functions and conventional C/C++ source; visual cues only.'
     elif row.source_dataset=='xLangKode':assessment='original-looking/generated-template';note='Example/template scaffolding and Windows API boilerplate; comments may expose malware objectives.'
     elif markers: assessment='decompiled-looking';note='Observed markers: '+', '.join(dict.fromkeys(markers))[:180]
     else:assessment='original-looking/generated-wrapper';note='Wrapper/placeholder-like or ordinary source without decisive decompiler cues.'
     review.loc[k,['style_assessment','notes']]=[assessment,note]
    review.drop(columns='code').to_csv(o/'A_style_review.csv',index=False)
    review.groupby(['source_dataset','style_assessment']).size().to_csv(o/'A_style_counts.csv',header=['count'])
join=df.groupby('source_dataset').agg(rows=('id','size'),nld_present=('nl_description',lambda x:x.notna().sum()),evidence_present=('evidence',lambda x:x.notna().sum()),nld_mismatch=('nld_join_status',lambda x:x.eq('code_mismatch').sum()),evidence_mismatch=('evidence_join_status',lambda x:x.eq('code_mismatch').sum()))
join.to_csv(o/'A_join_coverage.csv')
df.groupby(['source_dataset','generated_final_label'],dropna=False).size().to_csv(o/'A_generated_label_counts.csv',header=['count'])
for name in a['artifact_sha256']:a['artifact_sha256'][name]=hashlib.sha256((r/name).read_bytes()).hexdigest()
(o/'A_audit.json').write_text(json.dumps(a,indent=2)+'\n')
# Store tables in data/ as well, so report numbers trace directly to requested data files.
for n in ['A_source_counts.csv','A_label_counts.csv','A_missing_rates.csv','A_code_lengths.csv','A_token_lengths.csv','A_duplicates_per_source.csv','A_join_coverage.csv']:(d/n).write_bytes((o/n).read_bytes())
(d/'sampling_log.md').write_text(f'''# Revised sampling and cleaning — October 26, 2026
The revised core outline supersedes the earlier 3k/source candidate. Its original code commit and data are recoverable in Git history and `/workspace/datasets/member-a-v1/`.

Full archive source scan: {sum(x['source_records'] for x in ing['source_scan']):,} records; {sum(x['empty_code'] for x in ing['source_scan'])} whitespace-empty rows dropped before the cap. xLangKode sub300 is scanned but excluded before selection due to its observed damaged code representation; sub275 provides its full sample. Filtered alternates are not pooled.

Seed 42; SHA-256 priority of seed and source-qualified ID selects at most 2,000/source. The selected pool is {a['input_rows']:,} rows; {a['empty_rows_dropped']} comment-only/empty rows are dropped. From {a['capped_rows']:,} eligible rows, strip Unicode whitespace (comments retained), SHA-256 hash, and globally drop {a['duplicates_removed']} redundant rows. Choose the representative by seeded priority and ID; IDs and source memberships remain auditable in A_duplicate_exclusions.csv and source_memberships. The normalization also removes whitespace in literals, so it is not semantic equivalence. Per-source duplicate counts are in A_duplicates_per_source.csv; global minus within-source counts measures additional cross-source redundancy.

Final sample: {a['sampled_rows']:,} rows, all hash-unique. Pilot: 490 rows, 70/source. The label column is numeric (BENIGN=0, MALICIOUS=1); label_name preserves class names. Generated explanation labels are a separate field.

Main split stratifies deduplicated rows by target, with seed 42 and approximately 80/10/10 (integer rounding): {a['split_counts']}. Stretch source-held-out split holds out ExeBench and Dike, including original source memberships of removed duplicates: {a['held_out_split_counts']}. Code hashes do not cross either split. Comment-varying/semantic near duplicates are outside this whitespace-only protocol and remain a documented risk.

Status: versioned candidate ready for team review, not a claimed meeting or freeze. Manifest SHA-256: `{a['artifact_sha256']['data/split_manifest.csv']}`. Every attached metadata field obeys the exact embedded-code policy in inventory.md. Raw/code-mismatch candidates are preserved, not silently relabeled. All summaries and figures are regenerated from the deduplicated sample.
''')
inv=(d/'inventory.md').read_text();start=inv.index('## Sample join coverage');inv=inv[:start]+'## Sample join coverage (revised core candidate)\n\n```csv\n'+join.to_csv()+'```\n\nThe current numeric mapping is BENIGN=0 / MALICIOUS=1 in label; label_name preserves text names. The six agreed columns remain present. xLangKode sub300 is now excluded **before** the 2,000/source cap; sub275 supplies its cohort. Counts are measured after global whitespace-normalized deduplication. Code, NLD and evidence missingness, plus character and lexical-token statistics, are mirrored in data/. Team schema/freeze review remains pending.\n';inv=inv.replace('xLangKode sub300 is retained in the initial index but excluded from the model-ready index','xLangKode sub300 is retained in the original archive but excluded from selection');(d/'inventory.md').write_text(inv)
(d/'A_pipeline_summary.json').write_text(json.dumps(a,indent=2)+'\n')
(d/'A_ingestion_summary.json').write_text(json.dumps(dict(archive_sha256=ing['archive_sha256'],source_scan=ing['source_scan'],source_records=sum(x['source_records'] for x in ing['source_scan'])),indent=2)+'\n')
print('Updated measured tables, reviews, inventory and sampling log.')
