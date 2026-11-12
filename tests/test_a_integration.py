import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('a_handoff',Path(__file__).resolve().parents[1]/'scripts/check_a_handoff.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)


def test_a_claims_preserve_original_inputs_and_valid_evidence():
    result=a.check_annotations()
    assert result['rows']==20
    assert result['eligibility_assessment']=='not_adjudicated'
    assert result['prior_reference_exposure'] is True
    assert result['independence_certified'] is False


def test_annotation_fingerprint_rejects_tampering(tmp_path):
    import shutil,json
    root=Path(__file__).resolve().parents[1]
    for name in ['data/sample.parquet','docs/member_d/claim_annotation.xlsx','docs/member_d/annotations/A/claim_annotation_A.xlsx','docs/member_d/annotations/A/provenance.json']:
        p=tmp_path/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,p)
    p=tmp_path/'docs/member_d/annotations/A/provenance.json';d=json.loads(p.read_text());d['independence_certified']=True;p.write_text(json.dumps(d))
    with pytest.raises(ValueError,match='misrepresented'):a.check_annotations(tmp_path)


def test_handoff_recomputes_saved_b_and_c_metrics_without_inference():
    result=a.check_predictions()
    assert len(result)==6
    assert all(row['n'] in (1263,1279) for row in result)


def test_a_finalization_requires_no_personal_review_and_preserves_independence_disclosure():
    result=a.check_annotations()
    assert result['submission_status']=='final_a_submission'
    assert result['user_review_required'] is False
    assert result['independence_certified'] is False
