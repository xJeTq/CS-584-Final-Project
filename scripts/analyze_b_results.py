"""Export reviewed B coefficient/error analysis using locked models and predictions.

Review text lives in results/B_error_review_notes.json, separate from model code.
This script never fits a model or recomputes aggregate test performance.
Coefficient contexts come only from training rows. Error attributions are linear
feature contributions, not proof of program behavior or snippet-level truth.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import joblib
import numpy as np
import pandas as pd

from src.experiment_io import LOCK, check_locked_inputs, read_json
from src.diagnostics import select_errors
from src.normalize import code_tokens, normalize_code, normalize_neutralized

CHAR_ARTIFACTS = {'ub_', 'sub_', 'sub', ' sub_', ' sub', 'ub_4', 'b_4',
                  'sub_4', ' su', ' __', '_40', 'b_40', 'ub_40'}
TOKEN_ARTIFACTS = {'__golang', '__cdecl', '__stdcall', '__fastcall', '_DWORD',
                   'a1', 'a2', 'v1', 'v2', 'v3', 'v4', 'v5'}


def category(kind, feature, neutralized=False):
    if kind == 'token' and feature in TOKEN_ARTIFACTS:
        return ('decompiler artifact',
                'Decompiler-style calling convention, synthetic type or temporary/argument naming; not proof of origin or malicious behavior.')
    if kind == 'char' and neutralized and feature.strip() in {
            'OMP', 'COMP', 'MP_', 'ECOMP', 'ECOM', 'DECOM', 'DECO', 'COMP_',
            'OMP_', 'ECO', 'COM', 'DEC', 'DE'}:
        return ('decompiler artifact',
                'Fragment of the introduced DECOMP_* placeholder; retains presence/multiplicity of the replaced naming convention.')
    if kind == 'char' and feature in CHAR_ARTIFACTS:
        if feature == ' __':
            note = 'Prefix seen in calling-convention/decompiler-style annotations; not a named API call or proof of origin.'
        else:
            note = 'Fragment observed in sub_<hex> decompiler-style names; individual character fragments can also occur in unrelated identifiers.'
        return 'decompiler artifact', note
    return ('generic token',
            'Ordinary language/type/identifier or syntax/spacing fragment; does not uniquely identify an API or security-relevant operation.')


def training_contexts(training, kind, feature, neutralized, classification):
    examples = []
    for row in training.itertuples(index=False):
        normalized = normalize_neutralized(row.code) if neutralized else normalize_code(row.code)
        if kind == 'token':
            tokens = code_tokens(normalized)
            matches = [index for index, token in enumerate(tokens)
                       if token == feature or (index+1 < len(tokens)
                                               and token+' '+tokens[index+1] == feature)]
            if not matches:
                continue
            index = matches[0]
            text = ' '.join(tokens)
            start = len(' '.join(tokens[:index]))+(1 if index else 0)
        else:
            text = re.sub(r'\s{2,}', ' ', normalized)
            start = text.find(feature)
        if start < 0:
            continue
        context = text[max(0, start-65):start+len(feature)+95]
        if kind == 'char' and classification == 'decompiler artifact':
            if neutralized and feature != ' __' and 'DECOMP_' not in context:
                continue
            if feature == ' __' and not re.search(r'__(?:cdecl|fastcall|stdcall|golang|usercall)', context):
                continue
            if not neutralized and feature != ' __' and 'sub_' not in context:
                continue
        examples.append(dict(id=row.id, source_dataset=row.source_dataset, context=context))
        if len(examples) == 3:
            break
    if not examples:
        raise ValueError(f'No inspected training context for feature {feature!r}')
    return examples


def annotate_coefficients(lock, training):
    for name, item in lock['models'].items():
        table = pd.read_csv(f'results/B_pretest/B_validation_{name}_coefficients.csv',
                            keep_default_na=False)
        table.insert(0, 'model', name)
        for index, row in table.iterrows():
            classification, note = category(item['feature_kind'], row.feature, item['neutralized'])
            examples = training_contexts(training, item['feature_kind'], row.feature,
                                         item['neutralized'], classification)
            table.loc[index, 'category'] = classification
            table.loc[index, 'review_note'] = note
            table.loc[index, 'training_contexts'] = json.dumps(examples)
        table['review_method'] = 'Codex-assisted raw-code/context inspection; categories describe lexical cues, not behavioral truth'
        table['coefficient_convention'] = 'positive=MALICIOUS; negative=BENIGN; TF-IDF L2-normalized inputs'
        if name == lock['primary_model']:
            filename = 'results/B_coefficients.csv'
        elif item['neutralized']:
            filename = 'results/B_coefficients_neutralized.csv'
        else:
            filename = 'results/B_coefficients_token.csv'
        table.to_csv(filename, index=False)


def choose_errors(lock):
    chosen, seen = [], set()
    for name, partition in [(lock['primary_model'], 'test'), ('token', 'test'),
                            (lock['primary_model'], 'validation'), ('token', 'validation')]:
        path = (f'results/B_final_test/B_test_{name}_predictions.csv' if partition == 'test'
                else f'results/B_pretest/B_validation_{name}_predictions.csv')
        selected = select_errors(pd.read_csv(path), limit=5-len(chosen), exclude_ids=seen)
        for row in selected.drop(columns='error_type').to_dict('records'):
            chosen.append(dict(row, model=name, partition=partition))
            seen.add(row['id'])
        if len(chosen) == 5:
            return chosen
    raise ValueError('Fewer than five distinct real errors; report the actual shortage')


def annotate_errors(lock, data):
    data = data.set_index('id')
    reasons = {(item['model'], item['id']): item['reason']
               for item in read_json('results/B_error_review_notes.json')}
    result = []
    for index, row in enumerate(choose_errors(lock), 1):
        model = joblib.load(lock['models'][row['model']]['path'])
        code = data.loc[row['id'], 'code']
        vectorizer = model.named_steps['tfidf']
        classifier = model.named_steps['classifier']
        representation = vectorizer.transform([code]).tocsr()
        features = vectorizer.get_feature_names_out()
        contributions = [(features[i], float(value*classifier.coef_[0, i]))
                         for i, value in zip(representation.indices, representation.data)]
        contributions.sort(key=lambda pair: pair[1])
        negative = [(f, value) for f, value in contributions if value < 0][:5]
        positive = [(f, value) for f, value in contributions[::-1] if value > 0][:5]
        intercept = float(classifier.intercept_[0])
        logit = intercept+sum(value for _, value in contributions)
        if not np.isclose(1/(1+np.exp(-logit)), row['probability_malicious'], atol=1e-8, rtol=0):
            raise ValueError('Linear attribution does not reconstruct saved probability')
        identifiers = [token for token in code_tokens(normalize_code(code)) if token.isidentifier()]
        unknown = sorted({token for token in identifiers if token not in vectorizer.vocabulary_}) if row['model'] == 'token' else []
        result.append(dict(example=index, **row,
                           error_type='false_positive' if row['label'] == 0 else 'false_negative',
                           code_excerpt=code, review_reason=reasons[(row['model'], row['id'])],
                           top_malicious_contributions=json.dumps(positive),
                           top_benign_contributions=json.dumps(negative),
                           intercept=intercept, reconstructed_logit=logit,
                           oov_identifiers=json.dumps(unknown),
                           label_scope='SBAN source-cohort target; actual snippet maliciousness is not adjudicated',
                           review_method='Codex-assisted inspection of complete raw snippet and locked-model linear contributions'))
    pd.DataFrame(result).to_csv('results/B_error_examples.csv', index=False)


def main():
    lock = json.loads(LOCK.read_text())
    check_locked_inputs(lock)
    data = pd.read_parquet('data/sample.parquet').merge(
        pd.read_csv('data/split_manifest.csv')[['id', 'split']], on='id', validate='one_to_one')
    annotate_coefficients(lock, data[data['split'] == 'train'])
    annotate_errors(lock, data)
    print('Annotated primary/token/neutralized coefficient tables and five distinct error cases; no fitting or test metric rerun.')


if __name__ == '__main__':
    main()
