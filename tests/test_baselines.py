"""Guard leakage, literal preservation, label order and shared metric edge cases."""
import numpy as np
import pandas as pd
import pytest

from src.eval import evaluate_binary
from src.features import build_pipeline
from src.load_sban import normalized_hash
from src.normalize import code_tokens, neutralize_decompiler_names, normalize_code
from src.train_baselines import load_partitions


def test_comments_do_not_damage_literals_or_join_identifiers():
    code = 'int/**/x = 42; // delete me\n puts("https://host/a  b/*literal*/");'
    cleaned = normalize_code(code)
    assert cleaned == 'int x = 42; puts("https://host/a  b/*literal*/");'
    assert normalize_code(cleaned) == cleaned
    assert '42' in code_tokens(cleaned)
    assert 'puts' in code_tokens(cleaned)
    assert normalize_code("char c = '\\''; /* end */") == "char c = '\\'';"
    raw = 'auto x = R"tag(// keep\n/* raw */  text)tag"; // drop'
    assert normalize_code(raw) == raw.removesuffix(' // drop')


def test_neutralization_preserves_literals_api_names_and_identifier_boundaries():
    code = 'sub_aF12(v12, LODWORD(x), "sub_ab v12 LODWORD"); // v9\nmy_v12 = v1x;'
    changed = neutralize_decompiler_names(code)
    assert changed == ('DECOMP_FUNCTION(DECOMP_VARIABLE, DECOMP_MACRO(x), '
                       '"sub_ab v12 LODWORD"); // v9\nmy_v12 = v1x;')
    assert neutralize_decompiler_names('CreateRemoteThread(0, 1);') == 'CreateRemoteThread(0, 1);'


def test_shared_metric_values_and_order():
    result = evaluate_binary([0, 0, 1, 1], [0, 1, 1, 1], [.1, .7, .8, .9])
    assert result['confusion_matrix'] == [[1, 1], [0, 2]]
    assert result['accuracy'] == .75
    assert result['macro_f1'] == pytest.approx((2/3 + .8)/2)
    assert result['malicious_recall'] == 1
    assert result['benign_recall'] == .5
    assert result['auroc'] == 1
    assert evaluate_binary([1, 1], [1, 0], [.9, .4])['auroc'] is None
    assert evaluate_binary([0, 1], [0, 1])['auroc'] is None


@pytest.mark.parametrize('truth,pred,score', [([], [], []), ([0], [0, 1], None),
                                            ([2], [1], None), ([0], [0], [np.nan])])
def test_invalid_metrics_fail(truth, pred, score):
    with pytest.raises(ValueError):
        evaluate_binary(truth, pred, score)


@pytest.mark.parametrize('kind', ['token', 'char'])
def test_vectorizer_never_fits_evaluation_text(kind):
    model = build_pipeline(kind, min_df=1)
    model.fit(['int main(){return 0;}', 'int x(){return 1;}',
               'socket(0); connect(1);', 'socket(2); connect(3);'], [0, 0, 1, 1])
    before = dict(model.named_steps['tfidf'].vocabulary_)
    model.predict_proba(['NeverSeenSentinelQQQ();'])
    assert before == model.named_steps['tfidf'].vocabulary_
    assert not any('QQQ' in feature for feature in before)
    assert list(model.classes_) == [0, 1]


def test_manifest_join_uses_id_and_rejects_drift(tmp_path):
    rows = pd.DataFrame(dict(id=['a', 'b', 'c'], source_dataset=['x', 'y', 'x'],
                             code=['int a;', 'int b;', 'int c;'], label=[0, 1, 0]))
    rows['code_hash'] = rows.code.map(normalized_hash)
    path, manifest_path = tmp_path/'data.parquet', tmp_path/'manifest.csv'
    manifest = rows.drop(columns='code').assign(split=['train', 'validation', 'test'])
    manifest.iloc[::-1].to_csv(manifest_path, index=False)
    rows.to_parquet(path)
    joined = load_partitions(path, manifest_path)
    assert joined['split'].tolist() == ['train', 'validation', 'test']
    rows.loc[0, 'label'] = 1
    rows.to_parquet(path)
    with pytest.raises(ValueError, match='mismatch: label'):
        load_partitions(path, manifest_path)


def test_pilot_keeps_existing_split_assignments(tmp_path):
    rows = pd.DataFrame(dict(id=['a', 'b', 'c'], source_dataset=['x', 'y', 'x'],
                             code=['int a;', 'int b;', 'int c;'], label=[0, 1, 0]))
    rows['code_hash'] = rows.code.map(normalized_hash)
    manifest = rows.drop(columns='code').assign(split=['train', 'validation', 'test'])
    path, manifest_path = tmp_path/'pilot.parquet', tmp_path/'manifest.csv'
    rows.iloc[[0, 2]].to_parquet(path)
    manifest.to_csv(manifest_path, index=False)
    joined = load_partitions(path, manifest_path)
    assert joined.loc[joined['split'] == 'train', 'id'].tolist() == ['a']
    assert 'c' not in joined.loc[joined['split'].isin(['train', 'validation']), 'id'].tolist()
