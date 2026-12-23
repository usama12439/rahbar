"""Build the demo TijarahOS ERP databases used by Rahbar.

Each business gets its own SQLite database shaped like TijarahOS: companies,
products, branches, and stock that is *calculated from vouchers* (purchases,
transfers between branches and sales), the way the real ERP works.

Everything here is invented demo data. Run:  python scripts/seed_erp.py
Rahbar also runs this automatically the first time it starts.
"""
from __future__ import annotations

import json
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_DIR = ROOT / "var" / "erp"

SCHEMA = """
CREATE TABLE branches (id TEXT PRIMARY KEY, name_en TEXT, name_ur TEXT, name_ar TEXT, is_head INTEGER);
CREATE TABLE companies (id INTEGER PRIMARY KEY, name TEXT, tier TEXT, origin TEXT);
CREATE TABLE products (id TEXT PRIMARY KEY, company_id INTEGER, model TEXT, category TEXT, variant TEXT,
                       keys TEXT, use TEXT, attrs TEXT, sale_rate REAL, cost_rate REAL, reorder_level INTEGER);
CREATE TABLE vouchers (id INTEGER PRIMARY KEY, type TEXT, date TEXT, branch_id TEXT, to_branch_id TEXT, note TEXT);
CREATE TABLE rate_history (product_id TEXT, time TEXT, old_rate REAL, new_rate REAL);
CREATE TABLE voucher_lines (voucher_id INTEGER, product_id TEXT, qty INTEGER, rate REAL);
CREATE TABLE tasks (id TEXT PRIMARY KEY, created TEXT, type TEXT, title TEXT, detail TEXT, language TEXT,
                    status TEXT, source TEXT);
CREATE TABLE demand (id INTEGER PRIMARY KEY, time TEXT, session TEXT, query_key TEXT, category TEXT,
                     results INTEGER, in_stock INTEGER);
CREATE VIEW stock AS
  SELECT p.id AS product_id, b.id AS branch_id, COALESCE(SUM(
      CASE WHEN v.type = 'purchase' AND v.branch_id = b.id THEN l.qty
           WHEN v.type = 'sale' AND v.branch_id = b.id THEN -l.qty
           WHEN v.type = 'transfer' AND v.branch_id = b.id THEN -l.qty
           WHEN v.type = 'transfer' AND v.to_branch_id = b.id THEN l.qty
           ELSE 0 END), 0) AS qty
  FROM products p CROSS JOIN branches b
  LEFT JOIN voucher_lines l ON l.product_id = p.id
  LEFT JOIN vouchers v ON v.id = l.voucher_id
  GROUP BY p.id, b.id;
"""

# ------------------------------------------------------------------ tyres

TYRE_BRANDS = {
    "Aurion": ("premium", "Japan"), "Nordvik": ("premium", "Germany"),
    "Kestrel": ("mid", "South Korea"), "Sahara Grip": ("mid", "Thailand"),
    "Longway": ("value", "China"), "Redstone": ("value", "China"), "Dragon Road": ("value", "China"),
}
TYRE_LINES = {
    "Aurion": [("Serene A5", "comfort"), ("Tourer HP", "highway")],
    "Nordvik": [("Polar Sport", "performance"), ("EcoDrive 3", "economy")],
    "Kestrel": [("Ventura K2", "comfort"), ("TerraMax AT", "all-terrain")],
    "Sahara Grip": [("DuneRunner", "highway"), ("CityFlex", "economy")],
    "Longway": [("LW Comfort 1", "comfort"), ("LW Trail AT", "all-terrain")],
    "Redstone": [("RS City", "economy"), ("RS Highway", "highway")],
    "Dragon Road": [("DR Max", "comfort"), ("DR Cargo", "all-terrain")],
}
TIER = {
    "premium": ((420, 600), ["A", "A", "B"], (67, 70), (60000, 80000)),
    "mid": ((380, 520), ["B", "B", "C"], (69, 72), (45000, 60000)),
    "value": ((300, 440), ["C", "C", "B", "D"], (70, 74), (30000, 45000)),
}
SIZES = {
    "145/80R13": ["comfort", "economy"], "155/65R13": ["comfort", "economy"],
    "165/65R14": ["comfort", "economy", "highway"], "175/65R14": ["comfort", "economy", "highway"],
    "185/65R15": ["comfort", "economy", "highway", "performance"],
    "185/55R16": ["comfort", "economy", "highway", "performance"],
    "195/65R15": ["comfort", "economy", "highway", "performance"],
    "205/55R16": ["comfort", "economy", "highway", "performance"],
    "215/55R17": ["comfort", "highway", "performance"], "225/45R17": ["highway", "performance"],
    "225/60R17": ["comfort", "highway", "all-terrain"], "265/65R17": ["highway", "all-terrain"],
    # 215/60R17 is in demand but deliberately not stocked, so the reorder panel has something to show.
}


RIM_BASE = {13: 9000, 14: 11500, 15: 14500, 16: 18500, 17: 24500}  # PKR, mid-range tyre
TIER_MULT = {"premium": 1.45, "mid": 1.15, "value": 0.85}


def tyre_rate(size: str, tier: str, rnd) -> float:
    """Invented fixed sale rate in PKR, rounded to the nearest 100."""
    rim = int(size.split("R")[1])
    base = 39000 if size.startswith("265") else RIM_BASE[rim]
    return float(round(base * TIER_MULT[tier] * rnd.uniform(0.95, 1.05) / 100) * 100)


def tyre_products(rnd):
    out = []
    for size, uses in SIZES.items():
        for brand, (tier, _) in TYRE_BRANDS.items():
            for model, use in TYRE_LINES[brand]:
                if use not in uses or rnd.random() < 0.25:
                    continue
                tw, grip, noise, war = TIER[tier]
                out.append({
                    "brand": brand, "model": model, "category": "tyre", "variant": size, "keys": [size], "use": use,
                    "attrs": {"treadwear": rnd.randrange(tw[0], tw[1], 20), "wet_grip": rnd.choice(grip),
                              "noise_db": rnd.randint(*noise), "warranty_km": rnd.randrange(war[0], war[1] + 1, 5000)},
                    "rate": tyre_rate(size, tier, rnd),
                })
    return out


# ------------------------------------------------------------------ mobile accessories

MOBILE_BRANDS = {
    "VoltEdge": ("premium", "Germany"), "Shieldo": ("premium", "South Korea"),
    "AuraSound": ("premium", "Japan"), "Zentra": ("mid", "Vietnam"), "Kitecell": ("value", "China"),
}
MOBILE = [
    ("VoltEdge", "30W USB-C Charger", "charger", ["usb-c"], {"power_w": 30, "warranty_months": 18}, 79),
    ("VoltEdge", "45W Dual Charger", "charger", ["usb-c"], {"power_w": 45, "warranty_months": 18}, 119),
    ("Zentra", "25W USB-C Charger", "charger", ["usb-c"], {"power_w": 25, "warranty_months": 12}, 55),
    ("Kitecell", "20W USB-C Charger", "charger", ["usb-c"], {"power_w": 20, "warranty_months": 6}, 35),
    ("Kitecell", "12W Lightning Charger", "charger", ["lightning"], {"power_w": 12, "warranty_months": 6}, 29),
    ("VoltEdge", "USB-C to USB-C Cable 1m", "cable", ["usb-c"], {"power_w": 60, "warranty_months": 18}, 39),
    ("Kitecell", "USB-C Cable 1m", "cable", ["usb-c"], {"power_w": 27, "warranty_months": 3}, 15),
    ("VoltEdge", "USB-C to Lightning Cable 1m", "cable", ["lightning"], {"power_w": 20, "warranty_months": 18}, 49),
    ("Kitecell", "Lightning Cable 1m", "cable", ["lightning"], {"power_w": 12, "warranty_months": 3}, 12),
    ("Shieldo", "Armor Case iPhone 16", "case", ["iphone-16"], {"drop_m": 3.0, "warranty_months": 12}, 89),
    ("Shieldo", "Armor Case iPhone 15", "case", ["iphone-15"], {"drop_m": 3.0, "warranty_months": 12}, 89),
    ("Shieldo", "Clear Case iPhone 15", "case", ["iphone-15"], {"drop_m": 1.2, "warranty_months": 6}, 49),
    ("Kitecell", "Silicone Case iPhone 15", "case", ["iphone-15"], {"drop_m": 0.8, "warranty_months": 3}, 19),
    ("Zentra", "Slim Case iPhone 14", "case", ["iphone-14"], {"drop_m": 1.5, "warranty_months": 6}, 45),
    ("Kitecell", "Silicone Case iPhone 13", "case", ["iphone-13"], {"drop_m": 0.8, "warranty_months": 3}, 19),
    ("Shieldo", "Armor Case Galaxy S24", "case", ["galaxy-s24"], {"drop_m": 3.0, "warranty_months": 12}, 89),
    ("Zentra", "Slim Case Galaxy S24", "case", ["galaxy-s24"], {"drop_m": 1.5, "warranty_months": 6}, 45),
    ("Kitecell", "Silicone Case Galaxy S24", "case", ["galaxy-s24"], {"drop_m": 0.8, "warranty_months": 3}, 19),
    ("Zentra", "Slim Case Galaxy A55", "case", ["galaxy-a55"], {"drop_m": 1.5, "warranty_months": 6}, 39),
    ("Kitecell", "Silicone Case Redmi Note 13", "case", ["redmi-note-13"], {"drop_m": 0.8, "warranty_months": 3}, 15),
    ("AuraSound", "Pods Pro", "earbuds", ["any"], {"battery_h": 8, "warranty_months": 12}, 199),
    ("AuraSound", "Pods Lite", "earbuds", ["any"], {"battery_h": 6, "warranty_months": 12}, 99),
    ("Kitecell", "Buds 2", "earbuds", ["any"], {"battery_h": 5, "warranty_months": 6}, 49),
    ("VoltEdge", "PowerCore 20000", "power-bank", ["any"], {"capacity_mah": 20000, "power_w": 22, "warranty_months": 18}, 149),
    ("Zentra", "Go 10000", "power-bank", ["any"], {"capacity_mah": 10000, "power_w": 20, "warranty_months": 12}, 79),
    ("Kitecell", "Mini 10000", "power-bank", ["any"], {"capacity_mah": 10000, "power_w": 12, "warranty_months": 6}, 59),
]


def mobile_products(rnd):
    return [{"brand": b, "model": m, "category": c, "variant": "", "keys": k, "use": "", "attrs": a, "rate": r}
            for b, m, c, k, a, r in MOBILE]


BUSINESSES = {
    "al-majeed-tyres": {
        "brands": TYRE_BRANDS, "products": tyre_products,
        "branches": [("head_office", "Head Office", "ہیڈ آفس", "المكتب الرئيسي", 1),
                     ("city_branch", "City Branch", "سٹی برانچ", "فرع المدينة", 0),
                     ("highway_branch", "Highway Branch", "ہائی وے برانچ", "فرع الطريق السريع", 0)],
        "prefix": "T",
    },
    "noor-mobile": {
        "brands": MOBILE_BRANDS, "products": mobile_products,
        "branches": [("main_store", "Main Store", "مین اسٹور", "المتجر الرئيسي", 1),
                     ("mall_kiosk", "Mall Kiosk", "مال کیوسک", "كشك المول", 0),
                     ("north_branch", "North Branch", "نارتھ برانچ", "الفرع الشمالي", 0)],
        "prefix": "M",
    },
}


def build(slug: str, path: Path | None = None) -> Path:
    cfg = BUSINESSES[slug]
    rnd = random.Random(f"tijarahos-{slug}")
    path = path or DB_DIR / f"{slug}.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO branches VALUES (?,?,?,?,?)", cfg["branches"])
    brand_ids = {}
    for i, (name, (tier, origin)) in enumerate(cfg["brands"].items(), 1):
        brand_ids[name] = i
        db.execute("INSERT INTO companies VALUES (?,?,?,?)", (i, name, tier, origin))
    head = next(b[0] for b in cfg["branches"] if b[4])
    others = [b[0] for b in cfg["branches"] if not b[4]]
    vid = 0

    def voucher(vtype, date, branch, to=None, note=""):
        nonlocal vid
        vid += 1
        db.execute("INSERT INTO vouchers VALUES (?,?,?,?,?,?)", (vid, vtype, date, branch, to, note))
        return vid

    for n, p in enumerate(cfg["products"](rnd), 1):
        pid = f'{cfg["prefix"]}{n:03d}'
        cost_rate = round(p["rate"] * (0.78 if p["category"] == "tyre" else 0.6) / 10) * 10
        db.execute("INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (pid, brand_ids[p["brand"]], p["model"], p["category"], p["variant"],
                    json.dumps(p["keys"]), p["use"], json.dumps(p["attrs"]), p["rate"], cost_rate, 4))
        # Head office buys stock, sends some to each branch, and every branch sells some.
        target = {b: rnd.choice([0, 0, 2, 4, 6, 8, 12]) for b in [head, *others]}
        sold = {b: rnd.choice([0, 2, 4]) for b in target}
        bought = sum(target.values()) + sum(sold.values())
        if bought == 0:
            continue
        cost = cost_rate
        v = voucher("purchase", "2026-11-02", head, note="Supplier invoice")
        db.execute("INSERT INTO voucher_lines VALUES (?,?,?,?)", (v, pid, bought, cost))
        for b in others:
            qty = target[b] + sold[b]
            if qty:
                v = voucher("transfer", "2026-11-05", head, b, "Stock sent from head office")
                db.execute("INSERT INTO voucher_lines VALUES (?,?,?,?)", (v, pid, qty, None))
        for b, q in sold.items():
            if q:
                v = voucher("sale", "2026-12-10", b, note="Counter sale")
                db.execute("INSERT INTO voucher_lines VALUES (?,?,?,?)", (v, pid, q, p["rate"]))
    db.commit()
    db.close()
    return path


if __name__ == "__main__":
    for s in BUSINESSES:
        print("built", build(s))
