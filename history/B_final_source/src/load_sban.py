"""Canonical SBAN index loader. Archive adapter: src.ingest_archive."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

import pandas as pd
from sklearn.model_selection import train_test_split

SEED = 42
LABELS = {'B1': 'BENIGN', 'M1': 'MALICIOUS', 'BENIGN': 'BENIGN', 'MALICIOUS': 'MALICIOUS'}
# Keep literals intact; comments disappear; token boundaries remain unambiguous.
TOKEN = re.compile(r'R"(?P<delim>[^ ()\\\t\r\n]{0,16})\(.*?\)(?P=delim)"|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*.*?\*/|[A-Za-z_$][\w$]*|(?:\d[\w.]*)|>>=|<<=|->|\+\+|--|&&|\|\||==|!=|<=|>=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|<<|>>|::|[^\s]', re.S)


def lexical_hash(code: str) -> str:
    tokens = [m.group() for m in TOKEN.finditer(code) if not m.group().startswith(('//', '/*'))]
    return hashlib.sha256(json.dumps(tokens, ensure_ascii=False).encode()).hexdigest()


def normalized_hash(code: str) -> str:
    """Latest outline: SHA-256 of code with all Unicode whitespace stripped.

    Comments are retained. This is a lexical dataset protocol, not semantic identity:
    whitespace inside literals is also stripped, so representative mappings are logged.
    """
    return hashlib.sha256(re.sub(r'\s+', '', code).encode('utf-8')).hexdigest()


def token_count(code: str) -> int:
    """C/C++ lexer tokens excluding comments; not CodeBERT subword tokens."""
    return sum(not m.group().startswith(('//', '/*')) for m in TOKEN.finditer(code))


def load_sban(path: str | Path) -> pd.DataFrame:
    """Return canonical records; source-qualified IDs are JSON [source, local ID]."""
    path = Path(path).resolve()
    if path.suffix == '.jsonl':
        records = [json.loads(s) for s in path.read_text().splitlines() if s.strip()]
    elif path.suffix == '.json':
        records = json.loads(path.read_text())
    elif path.suffix == '.csv':
        records = pd.read_csv(path, dtype=str, keep_default_na=False).to_dict('records')
    else:
        raise ValueError('Expected .jsonl, .json or .csv canonical index')
    if not isinstance(records, list) or not records:
        raise ValueError('Index must contain records')
    rows = []
    for item in records:
        for key in ('id', 'source_dataset', 'label'):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f'Missing string field {key}')
        label = LABELS.get(item['label'].upper())
        if label is None:
            raise ValueError(f'Unknown label {item["label"]!r}; never infer from filenames')
        code = item.get('code')
        if code is None:
            if not item.get('code_path'):
                raise ValueError('Record requires code or code_path')
            target = (path.parent / item['code_path']).resolve()
            if not target.is_relative_to(path.parent):
                raise ValueError('code_path escapes dataset directory')
            code = target.read_text(encoding='utf-8')
        if not isinstance(code, str):
            raise ValueError('code must be text')
        row = dict(id=json.dumps([item['source_dataset'], item['id']], separators=(',', ':')),
                   source_dataset=item['source_dataset'], original_id=item['id'], code=code, label={'BENIGN': 0, 'MALICIOUS': 1}[label], label_name=label)
        for field in ('nl_description', 'evidence', 'conclusion', 'reasoning'):
            value = item.get(field)
            if isinstance(value, (list, dict)):
                value = json.dumps(value, ensure_ascii=False)
            row[field] = value if value not in ('', None) else None
        for field in ('subset', 'archive_source_path', 'nld_join_status', 'evidence_join_status',
                      'generated_final_label', 'candidate_nl_description', 'candidate_conclusion',
                      'candidate_reasoning', 'candidate_evidence', 'evidence_source_code'):
            row[field] = item.get(field)
        rows.append(row)
    df = pd.DataFrame(rows)
    if df.id.duplicated().any():
        raise ValueError('Duplicate (source_dataset,id); fix join before ingestion')
    if df.groupby('source_dataset').label.nunique().max() > 1:
        raise ValueError('Each source must have one verified label for this protocol')
    return df


def sample_sources(df, cap=2000, seed=SEED):
    df = df.copy()
    df['_priority'] = df.id.map(lambda x: hashlib.sha256(f'{seed}:{x}'.encode()).hexdigest())
    return df.sort_values(['source_dataset', '_priority', 'id']).groupby('source_dataset', sort=True).head(cap).drop(columns='_priority').reset_index(drop=True)


def make_splits(df, benign, malware, seed=SEED):
    group_column = 'split_group' if 'split_group' in df else 'code_hash'
    groups = df[[group_column, 'label']].rename(columns={group_column: 'group_hash'}).drop_duplicates()
    if groups.group_hash.duplicated().any():
        raise ValueError('Normalized duplicate group has conflicting labels')
    groups = groups.sort_values('group_hash')
    mapping = {}
    try:
        for label, part in groups.groupby('label'):
            train, rest = train_test_split(part.group_hash.tolist(), test_size=.2, random_state=seed)
            val, test = train_test_split(rest, test_size=.5, random_state=seed)
            mapping.update({h: s for s, hs in [('train', train), ('validation', val), ('test', test)] for h in hs})
        for source, label in ((benign, 0), (malware, 1)):
            part = df[df.source_dataset == source]
            if part.empty or set(part.label) != {label}:
                raise ValueError(f'Held-out source {source!r} must exist and have label {label}')
        touched = df.source_memberships.map(lambda x: bool(set(json.loads(x)) & {benign, malware})) if 'source_memberships' in df else df.source_dataset.isin([benign, malware])
        held = set(df.loc[touched, group_column])
        held_mapping = {h: 'test' for h in held}
        for label, part in groups[~groups.group_hash.isin(held)].groupby('label'):
            train, val = train_test_split(part.group_hash.tolist(), test_size=1/9, random_state=seed)
            held_mapping.update({h: s for s, hs in [('train', train), ('validation', val)] for h in hs})
        if set(groups[~groups.group_hash.isin(held)].label) != {0, 1}:
            raise ValueError('Held-out experiment leaves no training groups for one class')
    except ValueError as exc:
        raise ValueError(f'Cannot create reviewed splits: {exc}') from exc
    out = df[['id', 'source_dataset', 'label', 'label_name', 'code_hash']].copy()
    if 'source_memberships' in df:
        out['source_memberships'] = df.source_memberships
    for column in ('lexical_hash', 'split_group'):
        if column in df:
            out[column] = df[column]
    out['split'] = df[group_column].map(mapping)
    out['held_out_split'] = df[group_column].map(held_mapping)
    return out


def profile(df, results, write_style_review=True):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    results.mkdir(parents=True, exist_ok=True)
    counts = pd.crosstab(df.source_dataset, df.label_name)
    counts.to_csv(results / 'A_source_counts.csv')
    df.rename(columns={'label': 'target', 'label_name': 'label'}).groupby('label').size().to_csv(results / 'A_label_counts.csv', header=['count'])
    df.assign(code_length=df.code.str.len()).groupby('label_name').code_length.describe().rename_axis('label').to_csv(results / 'A_code_lengths.csv')
    df.assign(tokens=df.code.map(token_count)).groupby('label_name').tokens.describe().rename_axis('label').to_csv(results / 'A_token_lengths.csv')
    df.groupby('source_dataset')[['code', 'nl_description', 'evidence', 'conclusion', 'reasoning']].agg(lambda x: x.isna().mean()).to_csv(results / 'A_missing_rates.csv')
    ax = counts.plot.bar(stacked=True, figsize=(9, 5)); ax.set_ylabel('Samples'); ax.figure.tight_layout()
    ax.figure.savefig(results / 'A_label_distribution.png'); plt.close(ax.figure)
    fig, ax = plt.subplots()
    for label, part in df.groupby('label_name'):
        ax.hist(part.code.str.len(), bins=30, alpha=.5, label=label)
    ax.set(xlabel='Code length (characters)', ylabel='Samples'); ax.legend(); fig.tight_layout()
    fig.savefig(results / 'A_code_lengths.png'); plt.close(fig)
    if write_style_review:
        review = sample_sources(df, cap=10)[['id', 'source_dataset', 'code']].copy()
        review['style_assessment'] = ''; review['notes'] = ''
        review.to_csv(results / 'A_style_review.csv', index=False)


def run(input_path, output, results, benign, malware, cap=2000, seed=SEED, overwrite=False):
    if cap < 1:
        raise ValueError('cap must be positive')
    output, results = Path(output), Path(results)
    version_file = output / 'DATA_VERSION.json'
    if version_file.exists() and json.loads(version_file.read_text()).get('version') == 'model-input-v3':
        raise ValueError('This is the legacy whitespace-stage loader; do not overwrite corrected v3 '
                         'data. Use a fresh output directory, then the leakage-correction stage.')
    artifacts = [output / n for n in ['sample.parquet', 'pilot.parquet', 'split_manifest.csv']] + [results / n for n in ['A_audit.json','A_source_counts.csv','A_label_counts.csv','A_code_lengths.csv','A_missing_rates.csv','A_label_distribution.png','A_code_lengths.png','A_style_review.csv','A_token_lengths.csv','A_duplicate_exclusions.csv','A_duplicates_per_source.csv','A_empty_code_exclusions.csv']]
    if not overwrite and any(p.exists() for p in artifacts):
        raise FileExistsError('Output exists; review before using --overwrite')
    raw = load_sban(input_path)
    raw['code_hash'] = raw.code.map(normalized_hash)
    raw['lexical_hash'] = raw.code.map(lexical_hash)
    whitespace_empty = raw.code.str.strip().eq('')
    empty = whitespace_empty | raw.lexical_hash.eq(lexical_hash(''))
    capped = sample_sources(raw.loc[~empty], cap, seed)
    if capped.groupby('code_hash').label.nunique().max() > 1:
        raise ValueError('Normalized duplicate group has conflicting labels')
    priority = capped.id.map(lambda x: hashlib.sha256(f'{seed}:{x}'.encode()).hexdigest())
    ordered = capped.assign(_priority=priority).sort_values(['_priority', 'id'])
    duplicates = ordered[ordered.code_hash.duplicated()].copy()
    representatives = ordered.drop_duplicates('code_hash').set_index('code_hash').id
    duplicates['representative_id'] = duplicates.code_hash.map(representatives)
    df = ordered.drop_duplicates('code_hash').drop(columns='_priority').sort_values(['source_dataset', 'id']).reset_index(drop=True)
    memberships = capped.groupby('code_hash').source_dataset.agg(lambda x: json.dumps(sorted(set(x))))
    df['source_memberships'] = df.code_hash.map(memberships)
    manifest = make_splits(df, benign, malware, seed)
    output.mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)
    duplicates[['id', 'source_dataset', 'code_hash', 'representative_id']].to_csv(results / 'A_duplicate_exclusions.csv', index=False)
    capped.groupby('source_dataset').code_hash.agg(lambda x: int(x.duplicated().sum())).to_csv(results / 'A_duplicates_per_source.csv', header=['within_source_redundant_rows'])
    raw.loc[empty, ['id', 'source_dataset', 'code_hash']].to_csv(results / 'A_empty_code_exclusions.csv', index=False)
    df.to_parquet(output / 'sample.parquet', index=False)
    sample_sources(df, 70, seed).to_parquet(output / 'pilot.parquet', index=False)
    manifest.to_csv(output / 'split_manifest.csv', index=False)
    profile(df, results)
    audit = dict(seed=seed, cap_per_source=cap, input_sha256=hashlib.sha256(Path(input_path).read_bytes()).hexdigest(), normalization='Unicode whitespace stripped, comments retained; SHA-256', label_mapping={'BENIGN': 0, 'MALICIOUS': 1}, input_rows=len(raw), empty_rows_dropped=int(empty.sum()), whitespace_empty_rows=int(whitespace_empty.sum()), comment_only_rows=int((empty & ~whitespace_empty).sum()), capped_rows=len(capped), sampled_rows=len(df), duplicate_rows=int(capped.code_hash.duplicated().sum()), duplicates_removed=len(duplicates), unique_hashes=df.code_hash.nunique(), held_out_sources=[benign, malware], split_counts=manifest['split'].value_counts().to_dict(), held_out_split_counts=manifest.held_out_split.value_counts().to_dict(), status='candidate; requires team review', artifact_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts if p.exists() and p.name != 'A_audit.json'})
    (results / 'A_audit.json').write_text(json.dumps(audit, indent=2)+'\n')
    return audit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', required=True); p.add_argument('--output', default='data'); p.add_argument('--results', default='results')
    p.add_argument('--held-out-benign', required=True); p.add_argument('--held-out-malware', required=True)
    p.add_argument('--cap', type=int, default=2000); p.add_argument('--seed', type=int, default=SEED); p.add_argument('--overwrite', action='store_true')
    a = p.parse_args()
    print(json.dumps(run(a.input, a.output, a.results, a.held_out_benign, a.held_out_malware, a.cap, a.seed, a.overwrite), indent=2))

if __name__ == '__main__':
    main()
