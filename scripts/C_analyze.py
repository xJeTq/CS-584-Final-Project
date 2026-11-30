"""Member C analysis from saved CSVs only; never trains or predicts.

  python scripts/C_analyze.py --main C_main_L512 --short C_L256

Reads results/C_codebert.csv, results/C_runs/<main>/*_predictions.csv and B's frozen outputs
(results/B_baselines.csv, results/B_pretest/B_validation.csv, results/B_shortcut.csv,
results/B_final_test/B_test_char_predictions.csv). B's primary model is the one B selected
by validation before test (results/B_test_ledger.json), never chosen by test score.

Writes
  results/C_seqlen.csv        C4: validation macro-F1 and runtime at 256 vs 512
  results/C_comparison.csv    C5: best TF-IDF baseline vs CodeBERT
  results/C_shortcut.csv      C5: macro-F1 on comment-free vs neutralized input
  results/C_per_source.csv    CodeBERT test accuracy per source (same layout idea as B_per_source)
  results/C_disagreements.csv  paired predictions for all test disagreements
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd

from src.C_common import RESULTS

B_NAMES = {'token': 'Token TF--IDF + LR', 'char': 'Character TF--IDF + LR'}


def c_row(results, run, partition, view='normalized'):
    rows = results[(results.run == run) & (results.partition == partition) & (results.view == view)]
    if rows.empty:
        raise SystemExit(f'no row for run={run} partition={partition} view={view} in C_codebert.csv')
    return rows.iloc[-1]


def seqlen(results, short, main):
    rows = []
    for run in (short, main):
        r = c_row(results, run, 'validation')
        rows.append({'max_length': int(r.max_length), 'validation_macro_f1': r.macro_f1,
                     'validation_accuracy': r.accuracy, 'best_epoch': r.best_epoch,
                     'train_minutes': r.train_runtime_s/60, 'validation_errors': int(r.fp + r.fn)})
    pd.DataFrame(rows).to_csv(RESULTS/'C_seqlen.csv', index=False)
    return pd.DataFrame(rows)


def comparison(results, main):
    primary = json.loads((RESULTS/'B_test_ledger.json').read_text())['primary_model_selected_before_test']
    b_test = pd.read_csv(RESULTS/'B_baselines.csv').set_index('model').loc[primary]
    b_val = pd.read_csv(RESULTS/'B_pretest/B_validation.csv').set_index('model').loc[primary]
    c_test, c_val = c_row(results, main, 'test'), c_row(results, main, 'validation')
    rows = []
    for name, val, test in ((B_NAMES[primary], b_val, b_test),
                            (f'CodeBERT (max length {int(c_test.max_length)})', c_val, c_test)):
        rows.append({'model': name, 'validation_macro_f1': val.macro_f1, 'test_macro_f1': test.macro_f1,
                     'test_accuracy': test.accuracy, 'test_auroc': test.auroc,
                     'benign_recall': test.benign_recall, 'malicious_recall': test.malicious_recall,
                     'fp': int(test.fp), 'fn': int(test.fn)})
    pd.DataFrame(rows).to_csv(RESULTS/'C_comparison.csv', index=False)
    return primary, pd.DataFrame(rows)


def shortcut(results, main):
    rows = []
    b = pd.read_csv(RESULTS/'B_shortcut.csv')
    b = b[b.partition == 'test'].iloc[-1]
    rows.append({'model': 'Character TF--IDF + LR', 'protocol': 'retrained on neutralized code',
                 'original_macro_f1': b.original_macro_f1, 'neutralized_macro_f1': b.neutralized_macro_f1})
    neutral = results[(results.run == main) & (results.partition == 'test') & (results.view == 'neutralized')]
    if not neutral.empty:
        rows.append({'model': 'CodeBERT', 'protocol': 'same checkpoint, neutralized test input',
                     'original_macro_f1': c_row(results, main, 'test').macro_f1,
                     'neutralized_macro_f1': neutral.iloc[-1].macro_f1})
    else:
        print('[shortcut] CodeBERT neutralized test row missing; run the C5 --eval_only command')
    table = pd.DataFrame(rows)
    table['delta_macro_f1'] = table.neutralized_macro_f1 - table.original_macro_f1
    table.to_csv(RESULTS/'C_shortcut.csv', index=False)
    return table


def per_source(main):
    preds = pd.read_csv(RESULTS/f'C_runs/{main}/test_normalized_predictions.csv')
    table = (preds.assign(correct=preds.label == preds.prediction)
             .groupby(['source_dataset', 'label']).agg(n=('correct', 'size'), accuracy=('correct', 'mean'))
             .reset_index())
    table.to_csv(RESULTS/'C_per_source.csv', index=False)
    return table


def disagreements(main, primary):
    columns = ['id', 'label', 'prediction', 'probability_malicious']
    c = pd.read_csv(RESULTS/f'C_runs/{main}/test_normalized_predictions.csv')[columns]
    b = pd.read_csv(RESULTS/f'B_final_test/B_test_{primary}_predictions.csv')[columns]
    paired = c.merge(b, on=['id', 'label'], suffixes=('_codebert', '_tfidf'), validate='one_to_one')
    if len(paired) != len(c) or len(paired) != len(b):
        raise ValueError('Models must use identical test IDs and targets')
    differences = paired[paired.prediction_codebert != paired.prediction_tfidf]
    differences.to_csv(RESULTS/'C_disagreements.csv', index=False)
    print(f'{len(differences)} disagreements across {len(paired)} test IDs.')


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--main', default='C_main_L512', help='C3 run name')
    p.add_argument('--short', default='C_L256', help='C4 run name (max length 256)')
    args = p.parse_args(argv)
    results = pd.read_csv(RESULTS/'C_codebert.csv')
    if (results.run == args.short).any():
        print(seqlen(results, args.short, args.main).round(4).to_string(index=False))
    else:
        print(f'[seqlen] {args.short} not run yet')
    primary, table = comparison(results, args.main)
    print(table.round(4).to_string(index=False))
    print(shortcut(results, args.main).round(4).to_string(index=False))
    print(per_source(args.main).round(4).to_string(index=False))
    disagreements(args.main, primary)
    print('[out] results/C_seqlen.csv C_comparison.csv C_shortcut.csv C_per_source.csv C_disagreements.csv')


if __name__ == '__main__':
    main()
