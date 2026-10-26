import json
import pandas as pd
import pytest
from src.load_sban import load_sban, normalized_hash, lexical_hash, token_count, sample_sources, run


def fixture_index(tmp_path):
    rows = [dict(id=str(i), source_dataset=source, label=label, code=f'int f_{source}_{i}() {{ return {i}; }}', evidence=['return']) for source,label in [('benign_a','B1'),('benign_b','B1'),('malware_a','M1'),('malware_b','M1')] for i in range(60)]
    rows.append(dict(rows[0], id='duplicate'))
    rows.append(dict(id='empty',source_dataset='benign_a',label='B1',code='  '))
    p=tmp_path/'index.json'; p.write_text(json.dumps(rows)); return p


def test_normalization():
    assert normalized_hash('int x = 1;') == normalized_hash('int\tx=1;')
    assert normalized_hash('int x=1; //note') != normalized_hash('int x=1;')
    assert lexical_hash('int x=1;//note\n') == lexical_hash('int /*note*/ x=1;')
    assert lexical_hash('return "https://x";') != lexical_hash('return "https://y";')
    assert token_count('int x=1; // comment') == 5
    assert token_count('puts("/*literal*/");') == 5


def test_end_to_end(tmp_path):
    p=fixture_index(tmp_path)
    out=tmp_path/'out'; result=tmp_path/'results'
    audit=run(p,out,result,'benign_b','malware_b')
    assert audit['empty_rows_dropped']==1
    assert audit['duplicate_rows']==1
    sample=pd.read_parquet(out/'sample.parquet')
    manifest=pd.read_csv(out/'split_manifest.csv')
    assert len(sample)==240
    assert sample.code_hash.is_unique
    assert dict(zip(sample.label_name,sample.label))=={'BENIGN':0,'MALICIOUS':1}
    assert len(pd.read_csv(result/'A_duplicate_exclusions.csv'))==1
    assert 'code' in pd.read_csv(result/'A_missing_rates.csv').columns
    assert (result/'A_token_lengths.csv').exists()
    assert set(manifest['split'])=={'train','validation','test'}
    for field in ['split','held_out_split']:
        assert manifest.groupby('code_hash')[field].nunique().max()==1
        assert set(manifest.groupby(field).label.nunique())=={2}
    assert set(manifest.loc[manifest.source_dataset.isin(['benign_b','malware_b']),'held_out_split'])=={'test'}
    assert (result/'A_label_distribution.png').stat().st_size>100
    assert (result/'A_code_lengths.png').stat().st_size>100
    assert len(pd.read_csv(result/'A_style_review.csv'))==40
    assert sample_sources(sample,10).id.tolist()==sample_sources(sample.sample(frac=1),10).id.tolist()
    with pytest.raises(FileExistsError): run(p,out,result,'benign_b','malware_b')
    rerun=run(p,out,result,'benign_b','malware_b',overwrite=True)
    assert rerun['artifact_sha256']==audit['artifact_sha256']


def test_reject_bad_input(tmp_path):
    p=fixture_index(tmp_path); rows=json.loads(p.read_text())
    rows[0]['label']='unknown'; p.write_text(json.dumps(rows))
    with pytest.raises(ValueError,match='Unknown label'): load_sban(p)
    rows[0]['label']='B1'; rows[0].pop('code'); rows[0]['code_path']='../escape.c'; p.write_text(json.dumps(rows))
    with pytest.raises(ValueError,match='escapes'): load_sban(p)


def test_conflicting_duplicate_labels(tmp_path):
    p=fixture_index(tmp_path); rows=json.loads(p.read_text())
    rows[120]['code']=rows[0]['code']; p.write_text(json.dumps(rows))
    with pytest.raises(ValueError,match='conflicting labels'): run(p,tmp_path/'out',tmp_path/'r','benign_b','malware_b')
    assert not (tmp_path/'out').exists()


def test_cross_source_representative_retains_held_out_provenance(tmp_path):
    p=fixture_index(tmp_path);rows=json.loads(p.read_text())
    rows.append(dict(rows[0],id='shared',source_dataset='benign_b'))
    p.write_text(json.dumps(rows))
    a=run(p,tmp_path/'out',tmp_path/'results','benign_b','malware_b')
    df=pd.read_parquet(tmp_path/'out/sample.parquet')
    manifest=pd.read_csv(tmp_path/'out/split_manifest.csv')
    shared=df.loc[df.code_hash==normalized_hash(rows[0]['code'])].iloc[0]
    assert set(json.loads(shared.source_memberships))=={'benign_a','benign_b'}
    assert manifest.set_index('id').loc[shared.id,'held_out_split']=='test'
    assert a['duplicates_removed']==2
    assert len(df)==240
