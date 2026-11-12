from pathlib import Path
import hashlib,json,shutil
import pytest
from scripts.check_metadata_revision import validate

ROOT=Path(__file__).resolve().parents[1]


def test_metadata_revision_preserves_experiment_fields():
    assert validate(ROOT)==17


def test_revision_rejects_changed_coefficient_despite_updated_file_checksum(tmp_path):
    record=json.loads((ROOT/'docs/metadata_revision.json').read_text())
    item=next(row for row in record['changes'] if row['kind']=='review_method wording only')
    p=tmp_path/item['path'];p.parent.mkdir(parents=True)
    # Mutate a non-review column while retaining valid CSV structure.
    import csv,io
    text=(ROOT/item['path']).read_text();reader=csv.DictReader(io.StringIO(text));rows=list(reader)
    rows[0]['coefficient']=str(float(rows[0]['coefficient'])+1)
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=reader.fieldnames);writer.writeheader();writer.writerows(rows)
    p.write_text(out.getvalue());item['after_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    record['changes']=[item];record['renames']=[]
    (tmp_path/'docs').mkdir(exist_ok=True);(tmp_path/'docs/metadata_revision.json').write_text(json.dumps(record))
    with pytest.raises(ValueError,match='Experiment fields changed'):validate(tmp_path)
