"""Regression checks for the two summaries produced from the frozen predictions."""
import pandas as pd
import pytest
from sklearn.metrics import f1_score

from scripts import C_analyze


def test_recomputing_disagreements_preserves_the_review(tmp_path, monkeypatch):
    results = C_analyze.RESULTS
    for name in ('C_runs/C_main_L512/test_normalized_predictions.csv',
                 'B_final_test/B_test_char_predictions.csv', 'C_disagreements.md'):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((results / name).read_bytes())
    monkeypatch.setattr(C_analyze, 'RESULTS', tmp_path)
    C_analyze.disagreements('C_main_L512', 'char')
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / 'C_disagreements.csv'),
                                  pd.read_csv(results / 'C_disagreements.csv'))
    assert (tmp_path / 'C_disagreements.md').read_bytes() == (results / 'C_disagreements.md').read_bytes()


def test_four_class_summary_uses_all_reviewed_claims():
    results = C_analyze.RESULTS
    scores = pd.read_csv(results / 'D_verifier_final.csv')
    summary, = pd.read_csv(results / 'D_verification_summary.csv').itertuples(index=False)
    labels = ['Supported', 'Partially Supported', 'Unsupported', 'Insufficient Evidence']
    assert scores.claim_id.is_unique
    assert summary.claims == len(scores) == 20
    assert summary.snippets == scores.sample_id.nunique()
    assert summary.rule_accuracy == pytest.approx(scores.reference_label.eq(scores.rule_label).mean())
    assert summary.rule_macro_f1 == pytest.approx(
        f1_score(scores.reference_label, scores.rule_label, labels=labels, average='macro', zero_division=0))
