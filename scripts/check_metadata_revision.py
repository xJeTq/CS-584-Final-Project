"""Validate presentation-only file revisions without rewriting original experiment records."""
from pathlib import Path
import csv,hashlib,io,json
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]


def semantic_hash(text):
    rows=list(csv.DictReader(io.StringIO(text)))
    payload=[{k:v for k,v in row.items() if k!='review_method'} for row in rows]
    return hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def worksheet_hash(blob):
    book=load_workbook(io.BytesIO(blob),read_only=True,data_only=True)
    try:cells={sheet.title:[list(row) for row in sheet.iter_rows(min_row=2,values_only=True)] for sheet in book}
    finally:book.close()
    return hashlib.sha256(json.dumps(cells,sort_keys=True,ensure_ascii=False,separators=(',',':'),default=str).encode()).hexdigest()


def validate(root=ROOT):
    root=Path(root);record=json.loads((root/'docs/metadata_revision.json').read_text())
    for item in record['changes']:
        content=(root/item.get('snapshot_path', item['path'])).read_bytes()
        if hashlib.sha256(content).hexdigest()!=item['after_sha256']:raise ValueError(f"Current checksum differs: {item['path']}")
        if item['kind']=='review_method wording only' and semantic_hash(content.decode())!=item['non_review_columns_sha256']:
            raise ValueError(f"Experiment fields changed: {item['path']}")
        if item['kind']=='workbook theme/title metadata only' and worksheet_hash(content)!=item['data_cells_sha256']:
            raise ValueError(f"Workbook data cells changed: {item['path']}")
    for item in record['renames']:
        if hashlib.sha256((root/item['after']).read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Renamed workbook payload changed')
    return len(record['changes'])

if __name__=='__main__':print('PASS: presentation metadata revisions, unchanged experiment fields and renamed workbook payload;',validate(),'files checked.')
