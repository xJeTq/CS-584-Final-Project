"""C2: how much does CodeBERT's 512-token limit cut, and does it hit one class harder?

Tokenizes the frozen TRAINING partition (B's comment-free view, i.e. exactly what the model
sees) with the CodeBERT byte-level BPE tokenizer (Lecture 6), without truncation.

  python -m src.C_truncation

Outputs
  results/C_token_lengths.csv      per-sample CodeBERT token counts
  results/C_truncation.csv         per class and per source: median, p90, % over 256/512,
                                   share of all tokens kept at 256/512
  report/figures/c_token_lengths.png
The LaTeX table is generated from the CSV by scripts/C_render_report.py.
"""
from __future__ import annotations

import argparse

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.C_common import RESULTS, ROOT, SAMPLE, VIEWS, load_partitions, model_input

NAMES = {0: 'BENIGN', 1: 'MALICIOUS'}


def summarize(group, lengths):
    lengths = np.asarray(lengths)
    return {'group': group, 'n': len(lengths), 'median_tokens': float(np.median(lengths)),
            'p90_tokens': float(np.percentile(lengths, 90)),
            'pct_over_256': 100*float((lengths > 256).mean()),
            'pct_over_512': 100*float((lengths > 512).mean()),
            'pct_tokens_kept_256': 100*float(np.minimum(lengths, 256).sum()/lengths.sum()),
            'pct_tokens_kept_512': 100*float(np.minimum(lengths, 512).sum()/lengths.sum())}


def summary_table(frame):
    rows = [summarize('All', frame['n_tokens'])]
    rows += [summarize(NAMES[label], frame.loc[frame.label == label, 'n_tokens']) for label in (0, 1)]
    rows += [summarize(f'{source} ({NAMES[label]})', group['n_tokens'])
             for (source, label), group in frame.groupby(['source_dataset', 'label'])]
    return pd.DataFrame(rows)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--model_name', default='microsoft/codebert-base')
    p.add_argument('--partition', default='train')
    p.add_argument('--view', choices=VIEWS, default='normalized')
    args = p.parse_args(argv)

    from transformers import AutoTokenizer, logging
    logging.set_verbosity_error()          # silence "longer than maximum" warnings
    tokenizer = AutoTokenizer.from_pretrained(args.model_name)

    frame = load_partitions(SAMPLE)[args.partition]
    texts = [model_input(code, args.view) for code in frame['code']]
    lengths = []
    for start in range(0, len(texts), 500):
        lengths += [len(ids) for ids in tokenizer(texts[start:start+500], truncation=False)['input_ids']]
    frame = frame.assign(n_tokens=lengths)
    frame[['id', 'source_dataset', 'label', 'n_tokens']].to_csv(RESULTS/'C_token_lengths.csv', index=False)

    table = summary_table(frame)
    table.to_csv(RESULTS/'C_truncation.csv', index=False)
    print(table.round(1).to_string(index=False))
    benign, malicious = table.iloc[1], table.iloc[2]
    print(f'\n[finding] >512 tokens: BENIGN {benign.pct_over_512:.1f}% vs MALICIOUS '
          f'{malicious.pct_over_512:.1f}% ({malicious.pct_over_512 - benign.pct_over_512:+.1f} pp); '
          f'tokens kept at 512: {benign.pct_tokens_kept_512:.1f}% vs {malicious.pct_tokens_kept_512:.1f}%')

    figure, axis = plt.subplots(figsize=(5.5, 3.2))
    bins = np.logspace(np.log10(max(frame.n_tokens.min(), 1)), np.log10(frame.n_tokens.max() + 1), 50)
    for label, color in ((0, 'tab:blue'), (1, 'tab:red')):
        axis.hist(frame.loc[frame.label == label, 'n_tokens'], bins=bins, density=True,
                  alpha=0.55, color=color, label=NAMES[label])
    for limit in (256, 512):
        axis.axvline(limit, color='black', linestyle='--', linewidth=1)
        axis.annotate(str(limit), (limit, 1), xycoords=('data', 'axes fraction'),
                      xytext=(3, -12), textcoords='offset points', fontsize=8)
    axis.set(xscale='log', xlabel='CodeBERT tokens per snippet (log scale)', ylabel='Density')
    axis.legend(frameon=False)
    figure.tight_layout()
    out = ROOT/'report/figures/c_token_lengths.png'
    figure.savefig(out, dpi=200)
    print(f'[out] results/C_token_lengths.csv, results/C_truncation.csv, {out.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
