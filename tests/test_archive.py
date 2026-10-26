import json
import zipfile
import pytest
from src import ingest_archive as a


def test_stream_join_and_quarantine(tmp_path,monkeypatch):
    zpath=tmp_path/'data.zip'
    source=[{'ID':'abc','source_code':'int x;'}, {'ID':'def','source_code':'int y;'}, {'ID':'empty','source_code':' '}]
    nld=[dict(ID='abc',NLD='first',source_code='int x;'),dict(ID='def',NLD='second',source_code='different')]
    ev=[dict(ID='abc.c',conclusion='c',reasoning='r',evidence='e\ttext',final_label='BENIGN',source_code='rewritten'),dict(ID='def.c',evidence='y',source_code='int y;')]
    with zipfile.ZipFile(zpath,'w') as z:
        z.writestr('sc.json',json.dumps(source));z.writestr('nld.json',json.dumps(nld))
        z.writestr('ev.txt','\n\n'.join(json.dumps(x).replace('\\t', '\t') for x in ev))
    monkeypatch.setattr(a,'SPECS',[('BODMAS','MALICIOUS','','sc.json','nld.json','ev.txt')])
    audit=a.ingest(zpath,tmp_path/'out',tmp_path/'results',cap=3)
    rows=[json.loads(s) for s in (tmp_path/'out/index.jsonl').read_text().splitlines()]
    assert audit['source_scan'][0]['empty_code']==1
    assert len(rows)==2
    first,second=rows
    assert first['nl_description']=='first'
    assert first['evidence'] is None and first['candidate_evidence']=='e\ttext'
    assert first['generated_final_label']=='BENIGN' and first['label']=='MALICIOUS'
    assert second['nl_description'] is None
    assert second['evidence']=='y'
    with pytest.raises(FileExistsError): a.ingest(zpath,tmp_path/'out',tmp_path/'results')


def test_xlang_malformed_release_excluded_before_cap(tmp_path,monkeypatch):
    zpath=tmp_path/'data.zip'
    with zipfile.ZipFile(zpath,'w') as z:
        for name,rows in [('good.json',[{'ID':'ok.c','source_code':'int x;'}]),('bad.json',[{'ID':'bad.c','source_code':r'//test\\nint x;'}]),('nld.json',[])]:
            z.writestr(name,json.dumps(rows))
    monkeypatch.setattr(a,'SPECS',[('xLangKode','MALICIOUS','sub275:','good.json','nld.json',None),('xLangKode','MALICIOUS','sub300:','bad.json','nld.json',None)])
    audit=a.ingest(zpath,tmp_path/'out',tmp_path/'results',cap=1)
    rows=[json.loads(s) for s in (tmp_path/'out/index.jsonl').read_text().splitlines()]
    assert len(rows)==1 and rows[0]['id']=='sub275:ok'
    assert sum(s['source_records'] for s in audit['source_scan'])==2
