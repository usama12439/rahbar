"""ERP connection layer.

Rahbar never keeps its own copy of the catalogue: every product, stock figure
and price comes from the business's ERP through a connector. A connector only
has to implement the methods of `ERPConnector`, so the same agent can sit on
top of TijarahOS or any other ERP.

`TijarahOSDemo` reads a local SQLite database shaped like TijarahOS, where stock
is calculated from purchase, transfer and sale vouchers.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Protocol

from .demo_seed import DB_DIR, build


class ERPConnector(Protocol):
    name: str

    def branches(self) -> list[dict]: ...
    def products(self) -> list[dict]: ...
    def stock(self, product_id: str) -> dict[str, int]: ...
    def create_task(self, type: str, title: str, detail: str, language: str) -> dict: ...
    def tasks(self, limit: int = 20) -> list[dict]: ...
    def close_task(self, task_id: str) -> bool: ...
    def log_demand(self, session: str, query_key: str, category: str, results: int, in_stock: bool) -> None: ...
    def demand(self) -> list[dict]: ...
    # Back-office methods used by the ERP screen (not by the agent).
    def summary(self) -> dict: ...
    def stock_table(self) -> list[dict]: ...
    def set_rate(self, product_id: str, rate: float) -> dict: ...
    def vouchers(self, limit: int = 30) -> list[dict]: ...
    def add_voucher(self, type: str, branch_id: str, lines: list[dict], to_branch_id: str | None = None, note: str = "") -> dict: ...


class TijarahOSDemo:
    """A light demo connector for a business on another ERP: products, stock from vouchers, tasks."""

    name = "Generic ERP connector (demo database)"
    full = False

    def __init__(self, slug: str, path: Path | None = None):
        self.slug = slug
        self.path = path or DB_DIR / f"{slug}.db"
        if not self.path.exists():
            build(slug, self.path)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row

    def _q(self, sql: str, args=()):
        with self._lock:
            return [dict(r) for r in self._db.execute(sql, args).fetchall()]

    def _x(self, sql: str, args=()):
        with self._lock:
            self._db.execute(sql, args)
            self._db.commit()

    # -- catalogue and stock
    def branches(self) -> list[dict]:
        return self._q("SELECT id, name_en, name_ur, name_ar, is_head FROM branches ORDER BY is_head DESC, id")

    def products(self) -> list[dict]:
        rows = self._q("""
            SELECT p.id, c.name AS brand, p.model, p.category, p.variant, p.keys, p.use, p.attrs,
                   p.sale_rate, c.tier, c.origin,
                   (SELECT COALESCE(SUM(qty), 0) FROM stock s WHERE s.product_id = p.id) AS in_stock_total
            FROM products p JOIN companies c ON c.id = p.company_id""")
        for r in rows:
            r["keys"] = json.loads(r["keys"])
            r["attrs"] = json.loads(r["attrs"])
        return rows

    def stock(self, product_id: str) -> dict[str, int]:
        return {r["branch_id"]: r["qty"] for r in
                self._q("SELECT branch_id, qty FROM stock WHERE product_id = ?", (product_id,))}

    # -- tasks for staff
    def create_task(self, type: str, title: str, detail: str, language: str) -> dict:
        task = {"id": "TSK-" + uuid.uuid4().hex[:5].upper(), "created": time.strftime("%Y-%m-%d %H:%M"),
                "type": type, "title": title, "detail": detail[:500], "language": language,
                "status": "open", "source": "Rahbar"}
        self._x("INSERT INTO tasks VALUES (:id,:created,:type,:title,:detail,:language,:status,:source)", task)
        return task

    def tasks(self, limit: int = 20) -> list[dict]:
        return self._q("SELECT * FROM tasks ORDER BY created DESC, rowid DESC LIMIT ?", (limit,))

    def close_task(self, task_id: str) -> bool:
        if not self._q("SELECT id FROM tasks WHERE id = ?", (task_id,)):
            return False
        self._x("UPDATE tasks SET status = 'closed' WHERE id = ?", (task_id,))
        return True

    # -- demand signals for the owner
    def log_demand(self, session: str, query_key: str, category: str, results: int, in_stock: bool) -> None:
        self._x("INSERT INTO demand (time, session, query_key, category, results, in_stock) VALUES (?,?,?,?,?,?)",
                (time.strftime("%Y-%m-%d %H:%M"), session[:8], query_key, category, results, int(in_stock)))

    def demand(self) -> list[dict]:
        return self._q("""SELECT query_key, category, COUNT(*) AS asks, MAX(in_stock) AS in_stock, MAX(results) AS results
                          FROM demand GROUP BY query_key, category ORDER BY asks DESC LIMIT 12""")


    # -- back office
    def stock_table(self) -> list[dict]:
        rows = self._q("""
            SELECT p.id, c.name AS brand, p.model, p.category, p.variant, c.tier, p.sale_rate, p.cost_rate,
                   p.reorder_level FROM products p JOIN companies c ON c.id = p.company_id
            ORDER BY p.category, p.variant, c.name, p.model""")
        stock = {}
        for r in self._q("SELECT product_id, branch_id, qty FROM stock"):
            stock.setdefault(r["product_id"], {})[r["branch_id"]] = r["qty"]
        for r in rows:
            r["stock"] = stock.get(r["id"], {})
            r["total"] = sum(r["stock"].values())
        return rows

    def summary(self) -> dict:
        rows = self.stock_table()
        return {
            "products": len(rows),
            "units": sum(r["total"] for r in rows),
            "stock_value_cost": round(sum(r["total"] * (r["cost_rate"] or 0) for r in rows)),
            "stock_value_sale": round(sum(r["total"] * (r["sale_rate"] or 0) for r in rows)),
            "low_stock": sum(1 for r in rows if r["total"] < r["reorder_level"]),
            "open_tasks": len([t for t in self.tasks(200) if t["status"] == "open"]),
            "sales_today": self._q("""SELECT COALESCE(SUM(l.qty * l.rate), 0) AS v FROM vouchers v
                                      JOIN voucher_lines l ON l.voucher_id = v.id
                                      WHERE v.type = 'sale' AND v.date = ?""", (time.strftime("%Y-%m-%d"),))[0]["v"],
        }

    def set_rate(self, product_id: str, rate: float) -> dict:
        if rate <= 0:
            raise ValueError("Rate must be more than zero.")
        old = self._q("SELECT sale_rate FROM products WHERE id = ?", (product_id,))
        if not old:
            raise KeyError(product_id)
        self._x("UPDATE products SET sale_rate = ? WHERE id = ?", (rate, product_id))
        self._x("INSERT INTO rate_history VALUES (?,?,?,?)", (product_id, time.strftime("%Y-%m-%d %H:%M"), old[0]["sale_rate"], rate))
        return {"id": product_id, "old_rate": old[0]["sale_rate"], "new_rate": rate}

    def vouchers(self, limit: int = 30) -> list[dict]:
        rows = self._q("SELECT * FROM vouchers ORDER BY id DESC LIMIT ?", (limit,))
        for v in rows:
            v["lines"] = self._q("""SELECT l.product_id, c.name || ' ' || p.model || CASE WHEN p.variant != '' THEN ' ' || p.variant ELSE '' END AS name,
                                           l.qty, l.rate FROM voucher_lines l JOIN products p ON p.id = l.product_id
                                           JOIN companies c ON c.id = p.company_id WHERE l.voucher_id = ?""", (v["id"],))
        return rows

    def add_voucher(self, type: str, branch_id: str, lines: list[dict], to_branch_id: str | None = None, note: str = "") -> dict:
        if type not in ("purchase", "sale", "transfer"):
            raise ValueError("Voucher type must be purchase, sale or transfer.")
        branches = {b["id"] for b in self.branches()}
        if branch_id not in branches or (type == "transfer" and (to_branch_id not in branches or to_branch_id == branch_id)):
            raise ValueError("Choose valid branches.")
        if not lines or any(int(l.get("qty", 0)) <= 0 for l in lines):
            raise ValueError("Every line needs a quantity of at least 1.")
        products = {p["id"]: p for p in self.stock_table()}
        for l in lines:
            p = products.get(l["product_id"])
            if not p:
                raise ValueError(f'Unknown product {l["product_id"]}.')
            if type in ("sale", "transfer") and p["stock"].get(branch_id, 0) < int(l["qty"]):
                raise ValueError(f'{p["brand"]} {p["model"]}: only {p["stock"].get(branch_id, 0)} at this branch.')
        with self._lock:
            cur = self._db.execute("INSERT INTO vouchers (type, date, branch_id, to_branch_id, note) VALUES (?,?,?,?,?)",
                                   (type, time.strftime("%Y-%m-%d"), branch_id, to_branch_id if type == "transfer" else None, note[:200]))
            vid = cur.lastrowid
            for l in lines:
                p = products[l["product_id"]]
                rate = l.get("rate") or (p["sale_rate"] if type == "sale" else p["cost_rate"] if type == "purchase" else None)
                self._db.execute("INSERT INTO voucher_lines VALUES (?,?,?,?)", (vid, l["product_id"], int(l["qty"]), rate))
            self._db.commit()
        return {"id": vid}


FULL_ERP = {"al-majeed-tyres"}


def connect(slug: str) -> ERPConnector:
    """Al Majeed Tyres runs on the full TijarahOS ERP. Other businesses use the light demo connector,
    to show that any ERP that implements `ERPConnector` works."""
    if slug in FULL_ERP:
        from .tijarah import TijarahERP
        return TijarahERP(slug)
    return TijarahOSDemo(slug)
