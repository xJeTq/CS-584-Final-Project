"""Quarantine xLangKode sub300's observed double-escaped/damaged code release."""
import argparse
import json
from pathlib import Path


def filter_index(input_path,output_path,audit_path):
    output_path=Path(output_path)
    if output_path.exists(): raise FileExistsError(output_path)
    kept=0;excluded=[]
    with open(input_path) as src,output_path.open('x') as out:
        for line in src:
            row=json.loads(line)
            if row.get('source_dataset')=='xLangKode' and row.get('subset')=='sub300':
                excluded.append(row['id']);continue
            kept+=1;out.write(line)
    audit=dict(kept_rows=kept,excluded_rows=len(excluded),excluded_ids=excluded,reason='xLangKode sub300 has doubly escaped line breaks and damaged quote representation; excluded as a whole release, not repaired. Original selected records remain in index.jsonl. Other seven-source coverage preserved via sub275.')
    Path(audit_path).write_text(json.dumps(audit,indent=2)+'\n')
    print('Quality filter:',kept,'kept;',len(excluded),'quarantined')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',default='data/raw/index.jsonl');p.add_argument('--output',default='data/raw/model_index.jsonl');p.add_argument('--audit',default='results/A_quality_filter.json');a=p.parse_args();filter_index(a.input,a.output,a.audit)
