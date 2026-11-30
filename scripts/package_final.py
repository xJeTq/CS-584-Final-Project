"""Package the implementation, experimental inputs and measured outputs."""
import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
# Every required file or glob must resolve, including when run outside a Git checkout.
FILES = (
    'README.md', 'CONTRIBUTIONS.md', 'requirements.txt', 'requirements.lock.txt', 'requirements-C.txt',
    'src/*.py', 'scripts/*.py', 'scripts/C_run_all.sh', 'tests/test_*.py',
    'data/sample.parquet', 'data/pilot.parquet', 'data/split_manifest.csv', 'data/DATA_VERSION.json',
    'data/V3_*.csv', 'data/*.md', 'docs/*.md', 'docs/member_d/*.md', 'docs/member_d/*.xlsx',
    'docs/member_d/*.csv', *(f'docs/member_d/annotations/{m}/claim_annotation_{m}.xlsx' for m in 'ABCD'),
    'docs/member_d/annotations/A/provenance.json',
    'history/member-a-core-v2/data/*.*', 'history/member-a-core-v2/results/A_*.*',
    'history/B_final_source/SNAPSHOT.json', 'history/B_final_source/src/train_baselines.py',
    'history/B_final_source/scripts/finalize_b_experiments.py',
    'results/README.md', 'results/A_ingestion.json', 'results/A_quality_filter.json', 'results/A_style_counts.csv',
    'results/data_v3/D_*.*', 'results/B_*.csv', 'results/B_*.json', 'results/B_*.txt', 'results/B_*.png',
    'results/B_pilot_validation/B_*.*', 'results/B_tune_validation/B_*.*',
    'results/B_baselines_validation/B_*.*', 'results/B_pretest/B_*.csv', 'results/B_final_test/B_*.*',
    'results/C_*.csv', 'results/C_test_ledger.json', 'results/C_disagreements.md', 'results/C_token_lengths.png',
    'results/C_runs/C_L256/*.*', 'results/C_runs/C_main_L512/*.*', 'results/D_*.csv',
    'results/D_verifier_final.csv', 'results/D_verification_summary.csv', 'docs/member_d/gold_claims.csv',
    'results/C_disagreements.csv', 'results/C_codebert.csv', 'results/B_baselines.csv',
)


def build(output):
    paths = set()
    for pattern in FILES:
        matches = [p for p in ROOT.glob(pattern) if p.is_file() and not p.is_symlink() and not p.name.startswith('.')]
        if not matches:
            raise FileNotFoundError(pattern)
        paths.update(matches)
    output.mkdir(parents=True, exist_ok=True)
    target = output / 'CS584-final.zip'
    with NamedTemporaryFile(dir=output, suffix='.zip', delete=False) as staging:
        temp = Path(staging.name)
    try:
        with ZipFile(temp, 'w', ZIP_DEFLATED) as archive:
            for path in sorted(paths):
                archive.write(path, path.relative_to(ROOT))
        with ZipFile(temp) as archive:
            if bad := archive.testzip():
                raise ValueError(f'Corrupt archive member: {bad}')
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    print(f'{target} ({len(paths)} files, {target.stat().st_size / 2**20:.1f} MiB)')
    print('SHA-256', hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    build(parser.parse_args().output)
