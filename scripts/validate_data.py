"""Validate real artifacts and recompute checksums; never treats a fixture as SBAN."""
from pathlib import Path
import hashlib
import json
import pandas as pd
r=Path(__file__).resolve().parents[1]
a=json.loads((r/'results/A_audit.json').read_text())
df=pd.read_parquet(r/'data/sample.parquet');p=pd.read_parquet(r/'data/pilot.parquet');m=pd.read_csv(r/'data/split_manifest.csv')
assert df.id.is_unique and m.id.is_unique and set(df.id)==set(m.id)
assert len(df)==a['sampled_rows'] and len(p)==490 and set(p.id)<=set(df.id)
assert df.groupby('code_hash').label.nunique().max()==1
for field in ['split','held_out_split']:
 assert m.groupby('code_hash')[field].nunique().max()==1
 assert set(m[field])=={'train','validation','test'}
assert set(m.loc[m.source_dataset.isin(a['held_out_sources']),'held_out_split'])=={'test'}
for name,expected in a['artifact_sha256'].items():
 assert hashlib.sha256((r/name).read_bytes()).hexdigest()==expected,name
print(f'PASS: {len(df):,} real rows; 490 pilot rows; manifest alignment, label consistency, both split isolation checks and artifact checksums.')
