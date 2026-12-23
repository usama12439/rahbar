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


class TijarahOSDemo:
    """TijarahOS demo database for one business."""

    name = "TijarahOS (demo database)"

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


def connect(slug: str) -> ERPConnector:
    return TijarahOSDemo(slug)
