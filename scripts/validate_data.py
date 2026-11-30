"""Validate the frozen v3 dataset, split groups and exclusion mappings."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.validate_current_data import validate


if __name__ == '__main__':
    validate(ROOT)
