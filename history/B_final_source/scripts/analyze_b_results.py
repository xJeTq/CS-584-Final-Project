"""Export reviewed B coefficient/error analysis using locked models and predictions.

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

from scripts.finalize_b_experiments import LOCK, check_locked_inputs
from src.normalize import code_tokens, normalize_code, normalize_neutralized

CHAR_ARTIFACTS = {'ub_', 'sub_', 'sub', ' sub_', ' sub', 'ub_4', 'b_4',
                  'sub_4', ' su', ' __', '_40', 'b_40', 'ub_40'}
TOKEN_ARTIFACTS = {'__golang', '__cdecl', '__stdcall', '__fastcall', '_DWORD',
                   'a1', 'a2', 'v1', 'v2', 'v3', 'v4', 'v5'}

# Assisted review of the five raw-code cases chosen by the pre-test sampling rule.
# These explanations describe model evidence and dataset limits, not adjudicated
# maliciousness or causal effects of individual features.
REASONS = {
    ('char', '["MalwareBazzar","b257536df03f7f6341365c7c0dcde27d462afe16bd6ed503aac02bd87dec4a0f"]'):
        'The cohort-positive sample is an empty main returning zero; negative signature fragments and the negative intercept dominate, and the snippet supplies no visible malicious behavior.',
    ('char', '["xLangKode","sub275:3217855"]'):
        'The template only prints a persistence message; print-related fragments and the negative intercept outweigh generic function-shape cues, producing a near-threshold FN against the source-cohort target.',
    ('token', '["ExeBench","1386947"]'):
        'Height-reader identifiers such as HeightsTileSet and RawHeightMask are OOV; positive weights on result and its bigrams outweigh ordinary punctuation, causing a cohort-label FP.',
    ('token', '["Sorel20m","d899a5f0642ee6cf843bdd919bc6b44815e3a59f29c0153ef59c7f50d0eb7a31"]'):
        'All three decompiler-style identifiers are OOV; void and call punctuation dominate this short external-call stub, producing a benign prediction despite its malware-source target.',
    ('token', '["ExeBench","564954"]'):
        'Both isEnd and isend are OOV; positive empty-parameter, bool and return features outweigh negative syntax features, so a simple flag accessor receives a cohort-label FP.'}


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
    order = [(lock['primary_model'], 'test'), ('token', 'test'),
             (lock['primary_model'], 'validation'), ('token', 'validation')]
    for name, partition in order:
        path = (f'results/B_final_test/B_test_{name}_predictions.csv' if partition == 'test'
                else f'results/B_pretest/B_validation_{name}_predictions.csv')
        data = pd.read_csv(path)
        errors = data.loc[data.label != data.prediction].copy()
        errors['confidence'] = np.maximum(errors.probability_malicious, 1-errors.probability_malicious)
        errors = errors.sort_values(['confidence', 'id'], ascending=[False, True])
        groups = {label: group.to_dict('records') for label, group in errors.groupby('label')}
        while any(groups.values()) and len(chosen) < 5:
            for label in [0, 1]:
                while groups.get(label):
                    row = groups[label].pop(0)
                    if row['id'] not in seen:
                        chosen.append(dict(row, model=name, partition=partition))
                        seen.add(row['id'])
                        break
                if len(chosen) == 5:
                    break
        if len(chosen) == 5:
            return chosen
    raise ValueError('Fewer than five distinct real errors; report the actual shortage')


def annotate_errors(lock, data):
    data = data.set_index('id')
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
                           code_excerpt=code, review_reason=REASONS[(row['model'], row['id'])],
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
