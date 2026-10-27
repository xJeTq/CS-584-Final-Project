"""Check real-data integrity, revised core requirements and report-source consistency."""
from pathlib import Path
import hashlib
import json
import re
import pandas as pd
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.load_sban import normalized_hash, token_count
R=Path(__file__).resolve().parents[1]
version=json.loads((R/'data/DATA_VERSION.json').read_text())
if version['version']=='model-input-v3':
 from src.validate_current_data import validate
 validate(R)
 raise SystemExit(0)
a=json.loads((R/'results/A_audit.json').read_text());ing=json.loads((R/'results/A_ingestion.json').read_text())
df=pd.read_parquet(R/'data/sample.parquet');p=pd.read_parquet(R/'data/pilot.parquet');m=pd.read_csv(R/'data/split_manifest.csv')
assert df.id.is_unique and m.id.is_unique and set(df.id)==set(m.id)
assert len(df)==a['sampled_rows'] and len(p)==490 and set(p.id)<=set(df.id)
assert set(df.label)=={0,1} and dict(zip(df.label_name,df.label))=={'BENIGN':0,'MALICIOUS':1}
assert df.code_hash.is_unique and df.code.map(normalized_hash).equals(df.code_hash)
assert df.groupby('source_dataset').size().max()<=2000
assert set(df.source_dataset)=={'CodeNet','ExeBench','BODMAS','MalwareBazzar','Sorel20m','Dike','xLangKode'}
assert df.code.str.strip().ne('').all()
for field in ['split','held_out_split']:
 assert m.groupby('code_hash')[field].nunique().max()==1 and set(m[field])=={'train','validation','test'}
 assert m.groupby(field).label.nunique().eq(2).all()
for label,part in m.groupby('label'):
 for split,ratio in [('train',.8),('validation',.1),('test',.1)]:
  assert abs(part['split'].eq(split).mean()-ratio)<=2/len(part)
held=df.source_memberships.map(lambda s:bool(set(json.loads(s))&set(a['held_out_sources'])))
assert set(m.set_index('id').loc[df.loc[held,'id'],'held_out_split'])=={'test'}
removed=pd.read_csv(R/'results/A_duplicate_exclusions.csv')
assert len(removed)==a['duplicates_removed'] and not set(removed.id)&set(df.id)
assert set(removed.representative_id)<=set(df.id)
assert a['capped_rows']-len(removed)==len(df)
for name,expected in a['artifact_sha256'].items():
 assert hashlib.sha256((R/name).read_bytes()).hexdigest()==expected,name
missing=pd.read_csv(R/'results/A_missing_rates.csv');assert {'code','nl_description','evidence'}<=set(missing)
for class_name,part in df.groupby('label_name'):
 observed=pd.read_csv(R/'results/A_token_lengths.csv').set_index('label').loc[class_name,'mean']
 assert abs(part.code.map(token_count).mean()-observed)<1e-8
for name in ['A_source_counts.csv','A_label_counts.csv','A_missing_rates.csv','A_code_lengths.csv','A_token_lengths.csv','A_duplicates_per_source.csv','A_join_coverage.csv']:
 assert (R/'data'/name).read_bytes()==(R/'results'/name).read_bytes()
for name in ['a_ingestion.tex','a_dataset.tex','a_future.tex','s5_management.tex']:
 text=(R/'report/sections'/name).read_text().lower()
 assert not re.search(r'not supplied|no measured|intentionally unfilled|provided materials',text),name
print(f'PASS: revised core data checks; {len(df):,} unique rows; 490 pilot rows; numeric labels, 2k cap, dedup mappings, stratified splits, held-out provenance, lengths, missingness and checksums.')
