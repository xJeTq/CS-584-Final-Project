"""Stream the supplied SBAN archive without extracting or executing dataset code."""
from __future__ import annotations
import argparse
import hashlib
import heapq
import json
from pathlib import Path
import zipfile
import ijson
import io
from .load_sban import normalized_hash

BASE = 'SBAN/M1/SBAN-MA-JUN25/'
XL = BASE + '5.xLangKode/'
# Use original, unfiltered subsets once each. Filtered versions are alternate releases.
SPECS = [
 ('CodeNet','BENIGN','', 'SBAN/B1/1.CodeNet/cn_source code.json','SBAN/B1/1.CodeNet/cn_nld.json',None),
 ('ExeBench','BENIGN','', 'SBAN/B1/2.ExeBench/eb_source_code.json','SBAN/B1/2.ExeBench/eb_nld.json',None),
 *[(name,'MALICIOUS','',BASE+folder+'/'+prefix+'_source_code.json',BASE+folder+'/'+prefix+'_nld.json',BASE+folder+'/'+prefix+'_evidance.'+ext) for name,folder,prefix,ext in [('BODMAS','1.BODMAS','b','txt'),('MalwareBazzar','2.MalwareBazzar','m','json'),('Sorel20m','3.Sorel20m','a','json'),('Dike','4.Dike','d','json')]],
 ('xLangKode','MALICIOUS','sub275:',XL+'Source Code/sub275/sc_sub275.json',XL+'NLD/sub275/nld_sub275v31.json',None),
 ('xLangKode','MALICIOUS','sub300:',XL+'Source Code/sub300/Dataset3_6jun_AI_output.json',XL+'NLD/sub300/Dataset3_6jun_AI_output_nld.json',XL+'Evidence/LLMJudment/Dataset3_6jun_AI_output.json'),
]


def records(z, name):
    with z.open(name) as f:
        first=f.read(256).lstrip()[:1]
    with z.open(name) as f:
        if first==b'[':
            yield from ijson.items(f,'item')
        else:
            # Evidence object streams contain raw tabs inside quoted strings.
            # strict=False preserves those characters; no structural repairs.
            decoder=json.JSONDecoder(strict=False)
            text=io.TextIOWrapper(f,encoding='utf-8');buffer='';eof=False
            while True:
                buffer=buffer.lstrip()
                if not buffer and eof: break
                try:
                    value,end=decoder.raw_decode(buffer)
                except json.JSONDecodeError:
                    if eof: raise
                    chunk=text.read(65536);eof=not chunk;buffer+=chunk
                    if len(buffer)>16*1024*1024: raise ValueError(f'Oversized/invalid object in {name}')
                    continue
                yield value
                buffer=buffer[end:]


def key(value):
    # Only remove the observed suffix, never guess IDs by row order/index.
    s=str(value)
    return s[:-2] if s.endswith('.c') else s


def code_text(value):
    if not isinstance(value,str):
        raise ValueError('source_code is not text')
    # ijson already performs the sole JSON unescaping step. Preserve code verbatim.
    return value


def ingest(archive, outdir, results, cap=2000, seed=42):
    outdir,results=Path(outdir),Path(results)
    target=outdir/'index.jsonl'
    if target.exists(): raise FileExistsError(target)
    selected={}; heaps={}; stats=[]; inventory=[]
    archive_hash=hashlib.file_digest(open(archive,'rb'),'sha256').hexdigest()
    with zipfile.ZipFile(archive) as z:
        listing=[dict(path=i.filename,size=i.file_size,crc32=f'{i.CRC:08x}') for i in z.infolist() if not i.is_dir()]
        for source,label,subset,sc,nld,ev in SPECS:
            seen=set(); scanned=empty=0
            heap=heaps.setdefault(source,[])
            for row in records(z,sc):
                scanned+=1
                rid=subset+key(row['ID'])
                if rid in seen: raise ValueError(f'Duplicate ID in {sc}: {rid}')
                seen.add(rid)
                code=code_text(row['source_code'])
                if not code.strip(): empty+=1;continue
                if subset=='sub300:': continue  # observed malformed release; scan but do not sample
                uid=json.dumps([source,rid],separators=(',',':'))
                priority=int(hashlib.sha256(f'{seed}:{uid}'.encode()).hexdigest(),16)
                item=(-priority,uid,dict(id=rid,source_dataset=source,label=label,code=code,subset=subset.rstrip(':'),archive_source_path=sc))
                if len(heap)<cap: heapq.heappush(heap,item)
                elif item[:2]>heap[0][:2]: heapq.heapreplace(heap,item)
            stats.append(dict(source=source,subset=subset,source_records=scanned,empty_code=empty))
            with z.open(sc) as f: first=f.read(1)
            inventory.append(dict(source=source,component='source',path=sc,format='JSON array' if first==b'[' else 'JSON object stream',join_key='ID with trailing .c removed, source + subset qualified'))
            print(source,subset,'scanned',scanned,'empty',empty,flush=True)
        for source,heap in heaps.items():
            for _,_,row in heap: selected[(source,row['id'])]=row
        # Join only selected records; count all metadata and ambiguous IDs explicitly.
        for source,label,subset,sc,nld,ev in SPECS:
            for component,path in [('nld',nld),('evidence',ev)]:
                if not path: continue
                count=matched=code_mismatch=0; seen=set()
                for row in records(z,path):
                    count+=1; rid=subset+key(row['ID'])
                    if rid in seen: raise ValueError(f'Ambiguous metadata ID in {path}: {rid}')
                    seen.add(rid)
                    dest=selected.get((source,rid))
                    if dest is None: continue
                    matched+=1
                    # A renamed source and a rewritten source are not interchangeable.
                    status='id_only'
                    if row.get('source_code') is not None:
                        status='exact_code' if row['source_code']==dest['code'] else 'code_mismatch'
                    dest[component+'_join_status']=status
                    if status=='code_mismatch': code_mismatch+=1
                    if component=='nld':
                        dest['nl_description']=row.get('NLD') if status!='code_mismatch' else None
                        if status=='code_mismatch': dest['candidate_nl_description']=row.get('NLD')
                    else:
                        for field in ['conclusion','reasoning','evidence']:
                            dest[field]=row.get(field) if status!='code_mismatch' else None
                            if status=='code_mismatch': dest['candidate_'+field]=row.get(field)
                        dest['generated_final_label']=row.get('final_label')
                        if status=='code_mismatch': dest['evidence_source_code']=row.get('source_code')
                inventory.append(dict(source=source,component=component,path=path,format='JSON array' if component=='nld' or source=='xLangKode' else 'JSON object stream',records=count,selected_id_matches=matched,selected_code_mismatches=code_mismatch,join_key='ID with trailing .c removed, source + subset qualified'))
                print(source,subset,component,'records',count,'matches',matched,'code mismatch',code_mismatch,flush=True)
    outdir.mkdir(parents=True,exist_ok=True);results.mkdir(parents=True,exist_ok=True)
    with target.open('w') as f:
        for _,row in sorted(selected.items()): f.write(json.dumps(row,ensure_ascii=False)+'\n')
    audit=dict(archive_sha256=archive_hash,archive_bytes=Path(archive).stat().st_size,seed=seed,cap=cap,source_scan=stats,inventory=inventory,archive_members=listing,selected_rows=len(selected),label_policy='B1=BENIGN; M1=MALICIOUS provenance labels, not generated final_label; malware-source snippets may be benign-looking',metadata_policy='Normalize .c suffix in ID; require exact embedded code match if available, otherwise quarantine candidate text. Never join by row order. ExeBench NLD has no code: ID-only join.',xlang_policy='Sample unfiltered sub275 only; scan but exclude malformed sub300 before sampling. Alternate filtered releases are not pooled; antivirus reports are aggregate, not joined.')
    (results/'A_ingestion.json').write_text(json.dumps(audit,indent=2)+'\n')
    return audit


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',required=True);p.add_argument('--output',default='data/raw');p.add_argument('--results',default='results');p.add_argument('--cap',type=int,default=2000);p.add_argument('--seed',type=int,default=42)
    a=p.parse_args();ingest(a.archive,a.output,a.results,a.cap,a.seed)

if __name__=='__main__': main()
