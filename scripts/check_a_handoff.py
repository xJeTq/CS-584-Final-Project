"""Read-only acceptance audit of Anthony's integration and annotation provenance."""
from pathlib import Path
import hashlib,json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from src.eval import evaluate_binary
from src.validate_current_data import validate

ROOT=Path(__file__).resolve().parents[1]
LABELS={'Supported','Partially Supported','Unsupported','Insufficient Evidence'}


def annotation_rows(path):
    wb=load_workbook(path,read_only=True,data_only=True)
    try:return [tuple(row) for row in wb['Claims'].iter_rows(min_row=3,max_col=8,values_only=True) if row[0]]
    finally:wb.close()


def check_annotations(root=ROOT):
    root=Path(root);base=root/'docs/member_d';p=base/'annotations/A/claim_annotation_A.xlsx'
    template=annotation_rows(base/'claim_annotation.xlsx');rows=annotation_rows(p)
    if len(rows)!=20 or [r[:5] for r in rows]!=[r[:5] for r in template]:raise ValueError('Changed claim IDs, source, text or numbered code')
    sample=pd.read_parquet(root/'data/sample.parquet').set_index('id')
    for cid,sid,source,claim,code,label,evidence,note in rows:
        if label not in LABELS or not str(note or '').strip():raise ValueError(f'Invalid/missing answer for {cid}')
        lines=code.splitlines();raw=[]
        for n,line in enumerate(lines,1):
            prefix,text=line.split(' | ',1)
            if int(prefix)!=n:raise ValueError(f'Changed line numbering for {cid}')
            raw.append(text)
        if sid not in sample.index or '\n'.join(raw).rstrip('\n')!=sample.loc[sid,'code'].rstrip('\n'):raise ValueError(f'Source mismatch for {cid}')
        if source!=sample.loc[sid,'source_dataset']:raise ValueError(f'Wrong source for {cid}')
        for first,last in re.findall(r'(\d+)(?:\s*[-–—]\s*(\d+))?',str(evidence or '')):
            if not 1<=int(first)<=int(last or first)<=len(lines):raise ValueError(f'Invalid evidence lines for {cid}')
    provenance=json.loads((p.parent/'provenance.json').read_text())
    if provenance['independence_certified'] or provenance['blinded_to_pilot_reference'] or not provenance['prior_exposure_to_pilot_labels']:raise ValueError('Review independence misrepresented')
    if provenance['status']!='final_a_submission' or provenance['user_review_required']:
        raise ValueError('A submission is not finalized under the delegated workflow')
    if provenance['eligibility_assessment']!='not_adjudicated':
        raise ValueError('Unsupported annotation eligibility ruling')
    if hashlib.sha256(p.read_bytes()).hexdigest()!=provenance['workbook_sha256']:raise ValueError('Annotation fingerprint mismatch')
    return dict(rows=20,notes_and_lines_checked=True,original_claims_and_code_preserved=True,independence_certified=False,prior_reference_exposure=True,eligibility_assessment=provenance['eligibility_assessment'],submission_status=provenance['status'],user_review_required=False)


def check_predictions(root=ROOT):
    root=Path(root);manifest=pd.read_csv(root/'data/split_manifest.csv').set_index('id')
    output=[]
    b=pd.read_csv(root/'results/B_baselines.csv').set_index('model')
    c=pd.read_csv(root/'results/C_codebert.csv')
    cases=[('B token',root/'results/B_final_test/B_test_token_predictions.csv',b.loc['token']),
           ('B char',root/'results/B_final_test/B_test_char_predictions.csv',b.loc['char'])]
    for _,row in c.iterrows():
        cases.append((f"C {row['run']}/{row['partition']}/{row['view']}",root/f"results/C_runs/{row['run']}/{row['partition']}_{row['view']}_predictions.csv",row))
    for name,path,record in cases:
        pred=pd.read_csv(path);partition=record.get('partition','test')
        if not pred.id.is_unique or set(pred.id)!=set(manifest.index[manifest['split'].eq(partition)]):raise ValueError(f'Wrong prediction IDs: {name}')
        if pred.label.tolist()!=manifest.loc[pred.id,'label'].tolist():raise ValueError(f'Wrong targets: {name}')
        if not pred.prediction.eq(pred.probability_malicious.ge(.5).astype(int)).all():raise ValueError(f'Wrong threshold: {name}')
        metrics=evaluate_binary(pred.label,pred.prediction,pred.probability_malicious)
        for field in ['accuracy','macro_f1','auroc']:
            if not np.isclose(metrics[field],record[field],atol=1e-12,rtol=0):raise ValueError(f'{name}: {field} differs from saved results')
        output.append(dict(name=name,n=len(pred),macro_f1=metrics['macro_f1']))
    return output


def main():
    validate(ROOT)
    result=dict(annotation=check_annotations(),predictions=check_predictions(),
                report_scope='Repository integration working draft; live Overleaf and final submission not changed',
                retrained_models=False,model_inference_repeated=False)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
