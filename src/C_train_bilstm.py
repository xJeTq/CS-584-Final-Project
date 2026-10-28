"""C6 fallback (only if no GPU by Oct 29): BiLSTM over CodeBERT's subword tokens (Lecture 5).

Embedding -> bidirectional LSTM (packed) -> masked max-pool -> dropout -> linear.
Same partitions, subsample, input view, max length, gradient clipping (1.0) and early
stopping on validation macro-F1 as the CodeBERT run; writes to the same results files.

  python -m src.C_train_bilstm --run_name C_bilstm_L512
  python -m src.C_train_bilstm --run_name C_bilstm_L256 --max_length 256 --eval_partitions validation
"""
from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence
from transformers import AutoTokenizer, logging

from src.C_common import (MODELS, RESULTS_CSV, RUNS, SAMPLE, VIEWS, append_results, env_info,
                          flat_metrics, load_partitions, model_input, reserve_test,
                          stratified_subsample, write_json)


class BiLSTMClassifier(nn.Module):
    def __init__(self, vocab_size, pad_id, embedding=128, hidden=128, dropout=0.3):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embedding, padding_idx=pad_id)
        self.lstm = nn.LSTM(embedding, hidden, batch_first=True, bidirectional=True)
        self.dropout = nn.Dropout(dropout)
        self.output = nn.Linear(2*hidden, 2)

    def forward(self, ids, lengths):
        packed = pack_padded_sequence(self.dropout(self.embedding(ids)), lengths.cpu(),
                                      batch_first=True, enforce_sorted=False)
        states, _ = pad_packed_sequence(self.lstm(packed)[0], batch_first=True, total_length=ids.size(1))
        mask = torch.arange(ids.size(1), device=ids.device)[None, :] < lengths[:, None]
        pooled = states.masked_fill(~mask.unsqueeze(-1), -1e4).max(dim=1).values
        return self.output(self.dropout(pooled))


def batches(ids, labels, size, pad_id, rng=None):
    order = rng.permutation(len(ids)) if rng is not None else np.arange(len(ids))
    for start in range(0, len(order), size):
        index = order[start:start+size]
        lengths = torch.tensor([len(ids[i]) for i in index])
        matrix = torch.full((len(index), int(lengths.max())), pad_id, dtype=torch.long)
        for row, i in enumerate(index):
            matrix[row, :len(ids[i])] = torch.tensor(ids[i])
        yield matrix, lengths, torch.tensor(labels[index])


@torch.no_grad()
def scores(model, ids, labels, size, pad_id, device):
    model.eval()
    out = [torch.softmax(model(m.to(device), l.to(device)), -1)[:, 1].cpu().numpy()
           for m, l, _ in batches(ids, labels, size, pad_id)]
    return np.concatenate(out)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--run_name', default='C_bilstm_L512')
    p.add_argument('--tokenizer', default='microsoft/codebert-base')
    p.add_argument('--view', choices=VIEWS, default='normalized')
    p.add_argument('--max_length', type=int, default=512)
    p.add_argument('--train_subsample', type=int, default=5000)
    p.add_argument('--epochs', type=int, default=10)
    p.add_argument('--patience', type=int, default=2)
    p.add_argument('--lr', type=float, default=1e-3)
    p.add_argument('--batch_size', type=int, default=32)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--eval_partitions', default='validation,test')
    args = p.parse_args(argv)

    logging.set_verbosity_error()
    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    run_dir, model_dir = RUNS/args.run_name, MODELS/args.run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer)
    partitions = load_partitions(SAMPLE)

    def encode(frame):
        texts = [model_input(code, args.view) for code in frame['code']]
        return (tokenizer(texts, truncation=True, max_length=args.max_length)['input_ids'],
                frame['label'].to_numpy(dtype=int))

    train = stratified_subsample(partitions['train'], args.train_subsample, args.seed)
    train_ids, train_y = encode(train)
    val_ids, val_y = encode(partitions['validation'])
    model = BiLSTMClassifier(len(tokenizer), tokenizer.pad_token_id).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    loss_fn, history = nn.CrossEntropyLoss(), []
    best, best_epoch, waited = -1.0, None, 0
    checkpoint = model_dir/'best.pt'
    start = time.time()
    for epoch in range(1, args.epochs + 1):
        model.train()
        total = 0.0
        for matrix, lengths, y in batches(train_ids, train_y, args.batch_size, tokenizer.pad_token_id, rng):
            optimizer.zero_grad()
            loss = loss_fn(model(matrix.to(device), lengths.to(device)), y.to(device))
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)       # Lecture 5
            optimizer.step()
            total += loss.item()*len(y)
        score = scores(model, val_ids, val_y, args.batch_size, tokenizer.pad_token_id, device)
        f1 = flat_metrics(val_y, (score >= 0.5).astype(int), score)['macro_f1']
        history.append({'epoch': epoch, 'train_loss': total/len(train_y), 'eval_macro_f1': f1})
        print(history[-1])
        if f1 > best:
            best, best_epoch, waited = f1, epoch, 0
            torch.save(model.state_dict(), checkpoint)
        else:
            waited += 1
            if waited >= args.patience:                             # early stopping, Lecture 2
                break
    runtime = time.time() - start
    write_json(run_dir/'train_log.json', history)
    write_json(run_dir/'env.json', {**env_info(), 'run': args.run_name, 'args': vars(args)})
    model.load_state_dict(torch.load(checkpoint, map_location=device))

    rows = []
    for partition in [x.strip() for x in args.eval_partitions.split(',') if x.strip()]:
        if partition == 'test':
            reserve_test(args.run_name, args.view)
        frame = partitions[partition]
        ids, y = encode(frame)
        score = scores(model, ids, y, args.batch_size, tokenizer.pad_token_id, device)
        prediction = (score >= 0.5).astype(int)
        frame[['id', 'source_dataset', 'label']].assign(probability_malicious=score, prediction=prediction) \
            .to_csv(run_dir/f'{partition}_{args.view}_predictions.csv', index=False)
        rows.append({'run': args.run_name, 'model': 'BiLSTM (CodeBERT subwords)', 'view': args.view,
                     'partition': partition, 'max_length': args.max_length, 'truncation': 'head',
                     'lr': args.lr, 'epochs_max': args.epochs, 'best_epoch': best_epoch,
                     'effective_batch': args.batch_size, 'train_rows': len(train_y), 'seed': args.seed,
                     'train_runtime_s': round(runtime, 1), 'checkpoint': f'artifacts/C_models/{args.run_name}/best.pt',
                     **flat_metrics(y, prediction, score)})
    append_results(rows, RESULTS_CSV)


if __name__ == '__main__':
    main()
