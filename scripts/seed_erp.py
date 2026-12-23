"""Rebuild the demo TijarahOS databases from scratch:  python scripts/seed_erp.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rahbar.erp.demo_seed import BUSINESSES, build  # noqa: E402

for slug in BUSINESSES:
    print("built", build(slug))
