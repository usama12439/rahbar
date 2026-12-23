"""Rebuild the demo books from scratch:  python scripts/seed_erp.py

- the full TijarahOS ERP for Al Majeed Traders (head office and four shops, about three months of trading)
- the light connector database for Noor Mobile
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rahbar.erp.demo_seed import build as build_light  # noqa: E402
from rahbar.erp.tijarah import DB_DIR  # noqa: E402
from rahbar.erp.tijarah_seed import build as build_full  # noqa: E402

print("built", build_full(DB_DIR / "al-majeed-tyres-tijarah.db"))
print("built", build_light("noor-mobile"))
