"""The agent's tools. Every answer Rahbar gives comes from what these return,
and every fact they return comes from the business's ERP."""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

from .business import Business
from .guardrails import redact

LOG_DIR = Path(__file__).resolve().parents[1] / "var"
_lock = threading.Lock()
TIER_ORDER = {"premium": 0, "mid": 1, "value": 2}
GRADE = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}


class Toolkit:
    """The tools for one business and one conversation."""

    def __init__(self, biz: Business, session: str = "", language: str = "en"):
        self.biz, self.session, self.language = biz, session, language

    # ---------------------------------------------------------- helpers
    def _public(self, p: dict) -> dict:
        out = {k: p[k] for k in ("id", "brand", "model", "category", "variant", "tier", "origin", "use", "in_stock_total")}
        out["specs"] = {m["key"]: p["attrs"][m["key"]] for m in self.biz.profile["metrics"] if m["key"] in p["attrs"]}
        if self.biz.policies["share_prices"] and p["sale_rate"] is not None:
            out["price"] = p["sale_rate"]
            out["currency"] = self.biz.profile["currency"]
        return out

    def _product(self, pid: str) -> dict | None:
        return next((p for p in self.biz.products() if p["id"] == pid), None)

    # ---------------------------------------------------------- tools
    def find_fit(self, item: str) -> dict:
        """Find what fits a customer's vehicle or device, e.g. 'Corolla' (tyre sizes) or 'iPhone 15' (compatible accessories)."""
        q = (item or "").lower()
        best = None
        for f in self.biz.fitment:
            for name in [f["name"].lower(), *f["aliases"]]:
                if name and re.search(rf"(?<!\w){re.escape(name.lower())}(?!\w)", q):
                    if best is None or len(name) > best[1]:
                        best = (f, len(name))
        if not best:
            return {"found": False, "note": "Not in the compatibility table. Ask the customer for more detail."}
        return {"found": True, "name": best[0]["name"], "keys": best[0]["keys"]}

    def search_products(self, key: str = "", category: str = "", tier: str = "", origin: str = "",
                        use: str = "", limit: int = 4) -> dict:
        """Search the ERP catalogue. key: a size or compatibility key from find_fit. category: product type.
        tier: premium, mid or value. origin: country. use: e.g. highway or all-terrain. Returns stock totals."""
        keys = [k for k in re.split(r"[,\s]+", key or "") if k]
        norm = [self.biz.find_key(k) or k for k in keys]
        rows = self.biz.products()
        if norm:
            rows = [p for p in rows if "any" in p["keys"] or set(norm) & set(p["keys"])]
        if category:
            rows = [p for p in rows if p["category"] == category]
        for field, val in (("tier", tier), ("origin", origin), ("use", use)):
            if val:
                narrowed = [p for p in rows if str(p[field]).lower() == val.lower()]
                rows = narrowed or rows
        stocked = [p for p in rows if p["in_stock_total"] > 0]
        rows_out = stocked or rows
        first = self.biz.profile["metrics"][0]["key"]
        rows_out.sort(key=lambda p: (TIER_ORDER.get(p["tier"], 3), -float(p["attrs"].get(first, 0) or 0)))
        self.biz.erp.log_demand(self.session, (norm[0] if norm else ""), category, len(rows), bool(stocked))
        return {"key": norm[0] if norm else "", "category": category, "count": len(rows),
                "in_stock": bool(stocked), "products": [self._public(p) for p in rows_out[:limit]]}

    def compare_products(self, product_ids: list[str]) -> dict:
        """Compare two or three products on the specs this business cares about."""
        rows = [p for p in (self._product(i) for i in product_ids[:3]) if p]
        if len(rows) < 2:
            return {"error": "Need at least two valid product ids."}
        winners = {}
        for m in self.biz.profile["metrics"]:
            vals = [(p, p["attrs"].get(m["key"])) for p in rows if m["key"] in p["attrs"]]
            if len(vals) < 2:
                continue
            score = (lambda v: GRADE[v]) if m["better"] == "grade" else (lambda v: -v) if m["better"] == "low" else (lambda v: v)
            ranked = sorted(vals, key=lambda pv: score(pv[1]), reverse=True)
            if score(ranked[0][1]) != score(ranked[1][1]):
                winners[m["key"]] = ranked[0][0]["id"]
        return {"products": [self._public(p) for p in rows], "winners": winners}

    def check_stock(self, product_id: str) -> dict:
        """Live stock per branch from the ERP, calculated from purchase, transfer and sale vouchers."""
        p = self._product(product_id)
        if not p:
            return {"error": f"Unknown product {product_id}"}
        s = self.biz.erp.stock(product_id)
        return {"id": p["id"], "name": f'{p["brand"]} {p["model"]}', "variant": p["variant"],
                "branches": s, "total": sum(s.values())}

    def request_transfer(self, product_id: str, to_branch: str, quantity: int = 1) -> dict:
        """Ask staff to move stock to the branch the customer wants, as a task in the ERP."""
        p, s = self._product(product_id), self.biz.erp.stock(product_id)
        if not p or to_branch not in s:
            return {"error": "Unknown product or branch."}
        source = max(s, key=s.get)
        if s[source] < quantity:
            return {"error": "No branch has enough stock."}
        task = self.biz.erp.create_task(
            "transfer", f'Transfer {quantity} x {p["brand"]} {p["model"]} {p["variant"]}'.strip(),
            f"From {self.biz.branch_label(source, 'en')} to {self.biz.branch_label(to_branch, 'en')}, requested by a customer through Rahbar.",
            self.language)
        return {"task": task["id"], "from": source, "to": to_branch, "available_at_source": s[source]}

    def get_prices(self, product_ids: list[str]) -> dict:
        """Today's prices from the ERP, only if this business allows Rahbar to share them."""
        if not self.biz.policies["share_prices"]:
            return {"shared": False, "reason": self.biz.policies["price_reason"]}
        out = []
        for i in product_ids[:4]:
            p = self._product(i)
            if p and p["sale_rate"] is not None:
                out.append({"id": i, "name": f'{p["brand"]} {p["model"]}', "price": p["sale_rate"],
                            "currency": self.biz.profile["currency"]})
        return {"shared": True, "prices": out}

    def business_info(self) -> dict:
        """Opening hours, branches and the shop's policies."""
        return {"name": self.biz.name(), "industry": self.biz.profile["industry"]["en"],
                "hours": self.biz.profile["hours"]["en"], "branches": [b["name_en"] for b in self.biz.erp.branches()],
                "policies": self.biz.policies}

    def handoff_to_staff(self, reason: str, summary: str) -> dict:
        """Pass the conversation to a person, as a task in the ERP. Use for bookings, complaints,
        prices the shop doesn't share, or whenever you are not sure."""
        task = self.biz.erp.create_task("handoff", reason, redact(summary), self.language)
        return {"task": task["id"], "status": "Staff will reply during opening hours."}

    def as_functions(self) -> dict:
        return {n: getattr(self, n) for n in ("find_fit", "search_products", "compare_products", "check_stock",
                                              "request_transfer", "get_prices", "business_info", "handoff_to_staff")}


# ---------------------------------------------------------- conversation log

def log_turn(biz: str, session: str, language: str, user: str, reply: str, tools: list[str], handoff: bool) -> None:
    LOG_DIR.mkdir(exist_ok=True)
    row = {"time": time.strftime("%Y-%m-%d %H:%M"), "business": biz, "session": session[:8], "language": language,
           "user": redact(user)[:300], "tools": tools, "handoff": handoff}
    with _lock, open(LOG_DIR / "conversations.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_log(biz: str) -> list[dict]:
    p = LOG_DIR / "conversations.jsonl"
    if not p.exists():
        return []
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [r for r in rows if r.get("business") == biz]
