"""The agent's tools. Each one reads the shop's own data and returns plain dicts.

The language model can only answer from what these tools return, which keeps
answers grounded in the shop's real stock instead of the model's memory.
"""
from __future__ import annotations

import json
import re
import threading
import time
import uuid
from pathlib import Path

from .guardrails import redact

DATA = Path(__file__).parent / "data"
LOG_DIR = Path(__file__).resolve().parents[1] / "var"

_CATALOGUE = json.loads((DATA / "catalogue.json").read_text())["tyres"]
_VEHICLES = json.loads((DATA / "vehicles.json").read_text())["vehicles"]
SHOP = json.loads((DATA / "shop.json").read_text())
_BY_ID = {t["id"]: t for t in _CATALOGUE}
_lock = threading.Lock()

SIZE_RE = re.compile(r"(\d{3})\s*/\s*(\d{2})\s*[- ]?\s*Z?R\s*(\d{2})", re.IGNORECASE)
TIER_ORDER = {"premium": 0, "mid": 1, "value": 2}


def normalise_size(text: str) -> str | None:
    m = SIZE_RE.search(text or "")
    return f"{m.group(1)}/{m.group(2)}R{m.group(3)}" if m else None


def _public(t: dict) -> dict:
    """What the customer may see about a tyre (never a price)."""
    return {k: t[k] for k in (
        "id", "brand", "model", "size", "tier", "origin", "use", "load_index",
        "speed_rating", "treadwear", "wet_grip", "noise_db", "warranty_km")} | {
        "in_stock_total": sum(t["stock"].values())}


# ---------------------------------------------------------------- tools

def find_vehicle_size(vehicle: str) -> dict:
    """Find the usual tyre sizes for a car model, e.g. 'Corolla' or 'Honda City'."""
    q = (vehicle or "").lower().strip()
    best = None
    for v in _VEHICLES:
        names = [v["model"].lower(), f'{v["make"]} {v["model"]}'.lower(), *v["aliases"]]
        for name in names:
            if name and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", q):
                if best is None or len(name) > best[1]:
                    best = (v, len(name))
    if not best:
        return {"found": False, "vehicle": vehicle,
                "note": "Vehicle not in the fitment table. Ask the customer for the size printed on the tyre sidewall."}
    v = best[0]
    return {"found": True, "vehicle": f'{v["make"]} {v["model"]}', "sizes": v["sizes"],
            "note": "Sizes vary by year and trim. Ask the customer to confirm the size on the current tyre."}


def search_tyres(size: str, use: str | None = None, tier: str | None = None,
                 origin: str | None = None, in_stock_only: bool = True, limit: int = 4) -> dict:
    """Search the shop's catalogue by tyre size, with optional use (comfort, economy,
    highway, performance, all-terrain), tier (premium, mid, value) and origin country."""
    norm = normalise_size(size) or size
    rows = [t for t in _CATALOGUE if t["size"] == norm]
    if use:
        rows = [t for t in rows if t["use"] == use.lower()] or rows
    if tier:
        rows = [t for t in rows if t["tier"] == tier.lower()] or rows
    if origin:
        rows = [t for t in rows if t["origin"].lower() == origin.lower()] or rows
    if in_stock_only:
        stocked = [t for t in rows if sum(t["stock"].values()) > 0]
        rows = stocked or rows
    rows.sort(key=lambda t: (TIER_ORDER[t["tier"]], -t["treadwear"]))
    return {"size": norm, "count": len(rows), "tyres": [_public(t) for t in rows[:limit]]}


def compare_tyres(tyre_ids: list[str]) -> dict:
    """Compare two or three tyres side by side on wear, wet grip, noise and warranty."""
    rows = [_BY_ID[i] for i in tyre_ids if i in _BY_ID][:3]
    if len(rows) < 2:
        return {"error": "Need at least two valid tyre ids to compare."}
    grip_rank = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
    winners = {
        "longest_life": max(rows, key=lambda t: t["treadwear"])["id"],
        "best_wet_grip": max(rows, key=lambda t: grip_rank[t["wet_grip"]])["id"],
        "quietest": min(rows, key=lambda t: t["noise_db"])["id"],
        "longest_warranty": max(rows, key=lambda t: t["warranty_km"])["id"],
    }
    return {"tyres": [_public(t) for t in rows], "winners": winners}


def check_stock(tyre_id: str) -> dict:
    """Check how many of a tyre each branch has right now."""
    t = _BY_ID.get(tyre_id)
    if not t:
        return {"error": f"Unknown tyre id {tyre_id}"}
    return {"id": t["id"], "name": f'{t["brand"]} {t["model"]} {t["size"]}',
            "branches": {SHOP["branches"][b]["name"]: n for b, n in t["stock"].items()},
            "total": sum(t["stock"].values())}


def shop_info() -> dict:
    """Opening hours, branches and the shop's policies on prices and bookings."""
    return {"name": SHOP["name"], "hours": SHOP["hours"], "phone": SHOP["phone"],
            "branches": [b["name"] for b in SHOP["branches"].values()],
            "policies": SHOP["policies"]}


def handoff_to_staff(reason: str, summary: str, language: str = "en") -> dict:
    """Pass the conversation to a person at the shop. Use for prices, bookings,
    complaints, anything unsafe, or when you are not sure."""
    ticket = {
        "id": "H-" + uuid.uuid4().hex[:6].upper(),
        "time": time.strftime("%Y-%m-%d %H:%M"),
        "reason": reason,
        "summary": redact(summary)[:500],
        "language": language,
        "status": "open",
    }
    _append("handoffs.jsonl", ticket)
    return {"ticket": ticket["id"], "status": "Staff will reply during opening hours."}


# ---------------------------------------------------------------- logging

def log_turn(session: str, language: str, user: str, reply: str, tools: list[str], handoff: bool) -> None:
    _append("conversations.jsonl", {
        "time": time.strftime("%Y-%m-%d %H:%M"), "session": session[:8], "language": language,
        "user": redact(user)[:300], "reply_chars": len(reply), "tools": tools, "handoff": handoff,
    })


def _append(name: str, row: dict) -> None:
    LOG_DIR.mkdir(exist_ok=True)
    with _lock, open(LOG_DIR / name, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_log(name: str) -> list[dict]:
    p = LOG_DIR / name
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def get_tyre(tyre_id: str) -> dict | None:
    return _BY_ID.get(tyre_id)


TOOLS = {
    "find_vehicle_size": find_vehicle_size,
    "search_tyres": search_tyres,
    "compare_tyres": compare_tyres,
    "check_stock": check_stock,
    "shop_info": shop_info,
    "handoff_to_staff": handoff_to_staff,
}
