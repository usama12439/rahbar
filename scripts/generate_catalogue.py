"""Generate the synthetic tyre catalogue used by the Rahbar demo.

Every brand, model and number here is invented for the demo. No real
product, price or customer data is used. Run:  python scripts/generate_catalogue.py
"""
import json
import random
from pathlib import Path

random.seed(2027)

BRANDS = {
    # name: (tier, origin)
    "Aurion": ("premium", "Japan"),
    "Nordvik": ("premium", "Germany"),
    "Kestrel": ("mid", "South Korea"),
    "Sahara Grip": ("mid", "Thailand"),
    "Longway": ("value", "China"),
    "Redstone": ("value", "China"),
    "Dragon Road": ("value", "China"),
}

LINES = {
    "Aurion": [("Serene A5", "comfort"), ("Tourer HP", "highway")],
    "Nordvik": [("Polar Sport", "performance"), ("EcoDrive 3", "economy")],
    "Kestrel": [("Ventura K2", "comfort"), ("TerraMax AT", "all-terrain")],
    "Sahara Grip": [("DuneRunner", "highway"), ("CityFlex", "economy")],
    "Longway": [("LW Comfort 1", "comfort"), ("LW Trail AT", "all-terrain")],
    "Redstone": [("RS City", "economy"), ("RS Highway", "highway")],
    "Dragon Road": [("DR Max", "comfort"), ("DR Cargo", "all-terrain")],
}

TIER_RANGES = {
    # treadwear, wet grip choices, noise dB, warranty km
    "premium": ((420, 600), ["A", "A", "B"], (67, 70), (60000, 80000)),
    "mid": ((380, 520), ["B", "B", "C"], (69, 72), (45000, 60000)),
    "value": ((300, 440), ["C", "C", "B", "D"], (70, 74), (30000, 45000)),
}

SIZES = {
    "145/80R13": ["comfort", "economy"],
    "155/65R13": ["comfort", "economy"],
    "165/65R14": ["comfort", "economy", "highway"],
    "175/65R14": ["comfort", "economy", "highway"],
    "185/65R15": ["comfort", "economy", "highway", "performance"],
    "185/55R16": ["comfort", "economy", "highway", "performance"],
    "195/65R15": ["comfort", "economy", "highway", "performance"],
    "205/55R16": ["comfort", "economy", "highway", "performance"],
    "215/55R17": ["comfort", "highway", "performance"],
    "225/45R17": ["highway", "performance"],
    "225/60R17": ["comfort", "highway", "all-terrain"],
    "265/65R17": ["highway", "all-terrain"],
}

BRANCHES = ["head_office", "city_branch", "highway_branch"]


def load_speed(size: str) -> tuple[int, str]:
    width = int(size.split("/")[0])
    rim = int(size.split("R")[1])
    load = 70 + (width - 145) // 6 + (rim - 13) * 2
    speed = "T" if width < 175 else ("H" if width < 215 else "V")
    if size.startswith("265"):
        load, speed = 112, "S"
    return load, speed


def main() -> None:
    items = []
    n = 0
    for size, uses in SIZES.items():
        for brand, (tier, origin) in BRANDS.items():
            for model, use in LINES[brand]:
                if use not in uses:
                    continue
                if random.random() < 0.25:  # not every line in every size
                    continue
                tw_lo, tw_hi = TIER_RANGES[tier][0]
                noise_lo, noise_hi = TIER_RANGES[tier][2]
                w_lo, w_hi = TIER_RANGES[tier][3]
                load, speed = load_speed(size)
                n += 1
                stock = {b: random.choice([0, 0, 2, 4, 6, 8, 12]) for b in BRANCHES}
                items.append({
                    "id": f"T{n:03d}",
                    "brand": brand,
                    "model": model,
                    "size": size,
                    "tier": tier,
                    "origin": origin,
                    "use": use,
                    "load_index": load,
                    "speed_rating": speed,
                    "treadwear": random.randrange(tw_lo, tw_hi, 20),
                    "wet_grip": random.choice(TIER_RANGES[tier][1]),
                    "noise_db": random.randint(noise_lo, noise_hi),
                    "warranty_km": random.randrange(w_lo, w_hi + 1, 5000),
                    "stock": stock,
                })
    out = Path(__file__).resolve().parents[1] / "rahbar" / "data" / "catalogue.json"
    out.write_text(json.dumps({
        "_notice": "Synthetic demo data. All brands, models and figures are invented.",
        "tyres": items,
    }, indent=1, ensure_ascii=False))
    print(f"wrote {len(items)} tyres to {out}")


if __name__ == "__main__":
    main()
