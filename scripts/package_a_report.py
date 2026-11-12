"""Package a matched repository working draft; never claim an Overleaf export."""
from pathlib import Path
import hashlib,json,shutil,subprocess,zipfile

ROOT=Path(__file__).resolve().parents[1]
BASE='0ff2b17059ff7232b1ad759652a5a22d1eab0646'


def package(root=ROOT):
    root=Path(root);destination=root/'report/releases/member-a-integration-draft'
    destination.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(root/'report/main.pdf',destination/'report.pdf')
    files=[]
    for p in sorted((root/'report').rglob('*')):
        if p.is_file() and 'releases' not in p.relative_to(root/'report').parts and p.suffix in {'.tex','.sty','.png','.bib'}:files.append(p)
    files.extend(p for p in sorted((root/'results').rglob('*')) if p.is_file() and p.suffix in {'.csv','.json','.png'})
    files.extend(p for p in sorted((root/'data').glob('*')) if p.is_file() and p.suffix in {'.csv','.json'})
    files.append(root/'scripts/build_report.sh')
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    description=dict(status='integration working draft, not a submitted final or live Overleaf export',base_commit=BASE,
                     source_layout='Extract and run bash scripts/build_report.sh; source contains report/ and its relative figure dependencies',file_sha256=hashes)
    with zipfile.ZipFile(destination/'source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,str(p.relative_to(root)))
        z.writestr('SOURCE_MANIFEST.json',json.dumps(description,indent=2)+'\n')
    metadata=dict(status=description['status'],base_commit=BASE,source_sha256=hashlib.sha256((destination/'source.zip').read_bytes()).hexdigest(),
                  pdf_sha256=hashlib.sha256((destination/'report.pdf').read_bytes()).hexdigest(),compiled_from_this_source=True,
                  edited_live_overleaf=False,submitted_to_course=False)
    (destination/'manifest.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return destination

if __name__=='__main__':print(package())
