"""Member C: fine-tune microsoft/codebert-base on v3 (BENIGN=0, MALICIOUS=1).

Uses the Hugging Face sequence-classification recipe (AutoModelForSequenceClassification
+ Trainer); the transformer itself is not re-implemented. Run from the repository root:

  C1 smoke   python -m src.C_train_codebert --pilot --smoke
  C3 main    python -m src.C_train_codebert --run_name C_main_L512
  C4 L=256   python -m src.C_train_codebert --run_name C_L256 --max_length 256 --eval_partitions validation
  C5 shortcut python -m src.C_train_codebert --eval_only --run_name C_main_L512 --view neutralized

Defaults follow the checklist: <=5,000 training rows (stratified by source and label), max
length 512, lr 2e-5, 3 epochs, batch 8, gradient-norm clipping 1.0 (Lecture 5), default
dropout, best checkpoint by validation macro-F1 with early stopping (Lecture 2), seed 42.
Input is B's comment-free view (src.normalize.normalize_code) so both models see the same code.

Outputs
  artifacts/C_models/<run>/best/               checkpoint + tokenizer (git-ignored)
  results/C_runs/<run>/train_log.json          per-epoch loss and validation metrics
  results/C_runs/<run>/env.json                versions, GPU, args, manifest hash
  results/C_runs/<run>/<partition>_<view>_predictions.csv   id, source_dataset, label, probability_malicious, prediction
  results/C_codebert.csv                       one row per (run, partition, view); appended
  results/C_test_ledger.json                   test is scored once per (run, view)
"""
from __future__ import annotations

import argparse
import inspect
import time

import numpy as np
import pandas as pd
import torch
import transformers
from datasets import Dataset
from transformers import (AutoModelForSequenceClassification, AutoTokenizer,
                          DataCollatorWithPadding, EarlyStoppingCallback, Trainer,
                          TrainingArguments, set_seed)

from src.C_common import (MODELS, PILOT, RESULTS, RESULTS_CSV, RUNS, SAMPLE, VIEWS,
                          append_results, env_info, flat_metrics, load_partitions,
                          model_input, reserve_test, stratified_subsample, write_json)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--run_name', default=None)
    p.add_argument('--pilot', action='store_true', help='use data/pilot.parquet (C1 smoke test)')
    p.add_argument('--smoke', action='store_true', help='1 epoch, <=300 train rows, results kept out of C_codebert.csv')
    p.add_argument('--model_name', default='microsoft/codebert-base')
    p.add_argument('--view', choices=VIEWS, default='normalized')
    p.add_argument('--max_length', type=int, default=512)
    p.add_argument('--lr', type=float, default=2e-5)
    p.add_argument('--epochs', type=int, default=3)
    p.add_argument('--batch_size', type=int, default=8)
    p.add_argument('--grad_accum', type=int, default=1, help='OOM: --batch_size 4 --grad_accum 2 keeps effective batch 8')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--train_subsample', type=int, default=5000)
    p.add_argument('--max_grad_norm', type=float, default=1.0)
    p.add_argument('--weight_decay', type=float, default=0.01)
    p.add_argument('--patience', type=int, default=1)
    p.add_argument('--truncation', choices=['head', 'head_tail'], default='head')
    p.add_argument('--head_tokens', type=int, default=128, help='head_tail: leading tokens kept; rest from the end')
    p.add_argument('--eval_only', action='store_true', help='score an existing run checkpoint (C5)')
    p.add_argument('--eval_partitions', default='validation,test')
    return p.parse_args(argv)


def run_name(args):
    if args.run_name:
        return args.run_name if args.run_name.startswith('C_') else f'C_{args.run_name}'
    if args.smoke:
        return 'C_smoke'
    return f'C_L{args.max_length}_lr{args.lr:g}_s{args.seed}' + ('_headtail' if args.truncation == 'head_tail' else '')


# ------------------------------------------------------------------ tokenization
def tokenize_fn(tokenizer, max_length, mode, head_tokens):
    if mode == 'head':
        return lambda batch: tokenizer(batch['code'], truncation=True, max_length=max_length)

    budget = max_length - tokenizer.num_special_tokens_to_add(pair=False)

    def head_tail(batch):
        encoded = tokenizer(batch['code'], add_special_tokens=False, truncation=False)['input_ids']
        ids = []
        for tokens in encoded:
            if len(tokens) > budget:
                head = min(head_tokens, budget)
                tokens = tokens[:head] + (tokens[len(tokens) - (budget - head):] if budget > head else [])
            ids.append(tokenizer.build_inputs_with_special_tokens(tokens))
        return {'input_ids': ids, 'attention_mask': [[1] * len(x) for x in ids]}
    return head_tail


def to_dataset(frame, tokenizer, args):
    data = Dataset.from_dict({'code': [model_input(c, args.view) for c in frame['code']],
                              'labels': frame['label'].astype(int).tolist()})
    return data.map(tokenize_fn(tokenizer, args.max_length, args.truncation, args.head_tokens),
                    batched=True, remove_columns=['code'])


def positive_probability(logits):
    logits = logits[0] if isinstance(logits, tuple) else logits
    shifted = np.exp(logits - logits.max(axis=1, keepdims=True))
    return (shifted/shifted.sum(axis=1, keepdims=True))[:, 1]


def trainer_metrics(prediction):
    score = positive_probability(prediction.predictions)
    metrics = flat_metrics(prediction.label_ids, (score >= 0.5).astype(int), score)
    return {key: metrics[key] for key in ('macro_f1', 'accuracy', 'auroc')}


def training_arguments(args, output_dir):
    kwargs = dict(output_dir=str(output_dir), learning_rate=args.lr,
                  per_device_train_batch_size=args.batch_size,
                  per_device_eval_batch_size=args.batch_size*2,
                  gradient_accumulation_steps=args.grad_accum, num_train_epochs=args.epochs,
                  weight_decay=args.weight_decay, max_grad_norm=args.max_grad_norm,
                  save_strategy='epoch', save_total_limit=1, load_best_model_at_end=True,
                  metric_for_best_model='macro_f1', greater_is_better=True, logging_steps=50,
                  seed=args.seed, data_seed=args.seed, fp16=torch.cuda.is_available(),
                  report_to='none')
    names = inspect.signature(TrainingArguments.__init__).parameters
    kwargs['eval_strategy' if 'eval_strategy' in names else 'evaluation_strategy'] = 'epoch'
    return TrainingArguments(**kwargs)


def best_epoch(history):
    evaluations = [row for row in history if 'eval_macro_f1' in row]
    return max(evaluations, key=lambda row: row['eval_macro_f1'])['epoch'] if evaluations else None


# -------------------------------------------------------------------------- main
def main(argv=None):
    args = parse_args(argv)
    transformers.logging.set_verbosity_error()
    if args.smoke:
        args.epochs, args.train_subsample = 1, min(args.train_subsample, 300)
    set_seed(args.seed)
    name = run_name(args)
    run_dir, model_dir = RUNS/name, MODELS/name
    run_dir.mkdir(parents=True, exist_ok=True)
    best_dir = model_dir/'best'

    partitions = load_partitions(PILOT if args.pilot else SAMPLE)
    if args.smoke and 'test' in args.eval_partitions:
        args.eval_partitions = 'validation'          # never touch test in a smoke run
    for partition, frame in partitions.items():
        print(f'[data] {partition}: n={len(frame)} malicious={int(frame.label.sum())}')

    train_rows, train_runtime, epoch = None, None, None
    if args.eval_only:
        if not best_dir.exists():
            raise SystemExit(f'no checkpoint at {best_dir}; train {name} first')
        tokenizer = AutoTokenizer.from_pretrained(best_dir)
        model = AutoModelForSequenceClassification.from_pretrained(best_dir)
        history = (run_dir/'train_log.json')
        if history.exists():
            epoch = best_epoch(pd.read_json(history).to_dict('records'))
    else:
        tokenizer = AutoTokenizer.from_pretrained(args.model_name)
        train = stratified_subsample(partitions['train'], args.train_subsample, args.seed)
        train_rows = len(train)
        model = AutoModelForSequenceClassification.from_pretrained(
            args.model_name, num_labels=2, id2label={0: 'BENIGN', 1: 'MALICIOUS'},
            label2id={'BENIGN': 0, 'MALICIOUS': 1})
        print(f'[model] default dropout kept: hidden={model.config.hidden_dropout_prob}, '
              f'attention={model.config.attention_probs_dropout_prob}; train rows={train_rows}')
        trainer = Trainer(model=model, args=training_arguments(args, model_dir/'trainer'),
                          train_dataset=to_dataset(train, tokenizer, args),
                          eval_dataset=to_dataset(partitions['validation'], tokenizer, args),
                          data_collator=DataCollatorWithPadding(tokenizer),
                          compute_metrics=trainer_metrics,
                          callbacks=[EarlyStoppingCallback(early_stopping_patience=args.patience)])
        start = time.time()
        trainer.train()
        train_runtime = time.time() - start
        trainer.save_model(str(best_dir))
        tokenizer.save_pretrained(str(best_dir))
        write_json(run_dir/'train_log.json', trainer.state.log_history)
        epoch = best_epoch(trainer.state.log_history)
        model = trainer.model
        print(f'[train] {train_runtime/60:.1f} min; best epoch {epoch}; checkpoint {best_dir}')

    write_json(run_dir/('env_eval.json' if args.eval_only else 'env.json'),
               {**env_info(), 'run': name, 'args': vars(args)})

    scorer = Trainer(model=model, data_collator=DataCollatorWithPadding(tokenizer),
                     args=TrainingArguments(output_dir=str(model_dir/'eval_tmp'), report_to='none',
                                            per_device_eval_batch_size=args.batch_size*2,
                                            fp16=torch.cuda.is_available()))
    rows = []
    for partition in [p.strip() for p in args.eval_partitions.split(',') if p.strip()]:
        if partition == 'test' and not args.smoke:
            reserve_test(name, args.view)
        frame = partitions[partition]
        start = time.time()
        score = positive_probability(scorer.predict(to_dataset(frame, tokenizer, args)).predictions)
        eval_runtime = time.time() - start
        prediction = (score >= 0.5).astype(int)
        pd.DataFrame({'id': frame['id'], 'source_dataset': frame['source_dataset'],
                      'label': frame['label'], 'probability_malicious': score,
                      'prediction': prediction}).to_csv(
            run_dir/f'{partition}_{args.view}_predictions.csv', index=False)
        metrics = flat_metrics(frame['label'], prediction, score)
        rows.append({'run': name, 'model': 'CodeBERT', 'view': args.view, 'partition': partition,
                     'max_length': args.max_length, 'truncation': args.truncation, 'lr': args.lr,
                     'epochs_max': args.epochs, 'best_epoch': epoch,
                     'effective_batch': args.batch_size*args.grad_accum, 'train_rows': train_rows,
                     'seed': args.seed, 'train_runtime_s': None if train_runtime is None else round(train_runtime, 1),
                     'eval_runtime_s': round(eval_runtime, 1), 'checkpoint': str(best_dir.relative_to(MODELS.parents[1])),
                     **metrics})
        print(f'[{partition}/{args.view}] macro-F1={metrics["macro_f1"]:.4f} '
              f'acc={metrics["accuracy"]:.4f} AUROC={metrics["auroc"]} FP={metrics["fp"]} FN={metrics["fn"]}')

    append_results(rows, RESULTS/'C_runs/C_smoke_results.csv' if args.smoke else RESULTS_CSV)


if __name__ == '__main__':
    main()
