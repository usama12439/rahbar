"""TijarahOS ERP, Al Majeed Traders edition.

A working multi-branch ERP for a tyre business, modelled on the portal the
Al Majeed group uses: one head office that buys stock for every branch, four
shops that sell for cash or on credit (udhar), and books that are kept per
branch. All data here is invented.

What it does:
- Vouchers: purchase, purchase return, sale, sale return, stock transfer,
  opening stock, cash and bank receipts and payments, expenses, journal.
- Every posted voucher writes double-entry postings and stock moves. Stock is
  valued at moving average cost, so profit is real profit.
- Reports: "Your position" per branch (receivable + stock + cash + banks -
  payable), profit and loss, cash book, party ledgers, stock and aging.
- Users and rights, and a user log of every action.

Rahbar, the AI agent, is a user of this ERP with its own limited rights. It can
read items, stock and sale rates, and it can *request* things: a sale order, a
stock transfer or a staff task. It cannot post vouchers, change rates, see cost
prices or read ledgers. Staff approve its requests in the AI inbox, and every
request is in the user log.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from datetime import date, datetime
from pathlib import Path

DB_DIR = Path(__file__).resolve().parents[2] / "var" / "erp"

SCHEMA = """
CREATE TABLE branches (id TEXT PRIMARY KEY, name_en TEXT, name_ur TEXT, name_ar TEXT, is_head INTEGER,
                       kind TEXT, area TEXT);
CREATE TABLE users (id TEXT PRIMARY KEY, name TEXT, role TEXT, branch_id TEXT, rights TEXT, is_agent INTEGER DEFAULT 0);
CREATE TABLE companies (id INTEGER PRIMARY KEY, name TEXT, tier TEXT, origin TEXT);
CREATE TABLE items (id TEXT PRIMARY KEY, company_id INTEGER, model TEXT, category TEXT, size TEXT, keys TEXT,
                    use TEXT, attrs TEXT, sale_rate REAL, reorder_level INTEGER, active INTEGER DEFAULT 1);
CREATE TABLE parties (id INTEGER PRIMARY KEY, branch_id TEXT, kind TEXT, name TEXT, city TEXT, credit_days INTEGER);
CREATE TABLE accounts (id TEXT PRIMARY KEY, branch_id TEXT, kind TEXT, name TEXT);
CREATE TABLE vouchers (id INTEGER PRIMARY KEY, branch_id TEXT, vtype TEXT, vno INTEGER, date TEXT,
                       party_id INTEGER, to_branch_id TEXT, account_id TEXT, paid REAL DEFAULT 0, head TEXT,
                       amount REAL DEFAULT 0, note TEXT, status TEXT, created_by TEXT, created_at TEXT,
                       source TEXT DEFAULT 'erp', ref TEXT);
CREATE TABLE voucher_lines (voucher_id INTEGER, item_id TEXT, qty INTEGER, rate REAL, cost REAL);
CREATE TABLE postings (voucher_id INTEGER, branch_id TEXT, date TEXT, account TEXT, debit REAL, credit REAL);
CREATE TABLE moves (voucher_id INTEGER, branch_id TEXT, date TEXT, item_id TEXT, qty INTEGER, cost REAL);
CREATE TABLE rate_history (item_id TEXT, time TEXT, old_rate REAL, new_rate REAL, user_id TEXT);
CREATE TABLE tasks (id TEXT PRIMARY KEY, created TEXT, type TEXT, title TEXT, detail TEXT, language TEXT,
                    status TEXT, source TEXT, branch_id TEXT, voucher_id INTEGER);
CREATE TABLE demand (time TEXT, session TEXT, query_key TEXT, category TEXT, results INTEGER, in_stock INTEGER);
CREATE TABLE userlog (time TEXT, user_id TEXT, action TEXT, detail TEXT);
CREATE INDEX ix_post ON postings(branch_id, account);
CREATE INDEX ix_moves ON moves(item_id, branch_id);
CREATE INDEX ix_v ON vouchers(branch_id, vtype, date);
"""

VTYPES = {
    "OS": "Opening Stock", "PU": "Purchase Invoice", "PR": "Purchase Return", "SL": "Sales Invoice",
    "SR": "Sales Return", "TR": "Stock Transfer", "CR": "Cash Receipt", "CP": "Cash Payment",
    "BR": "Bank Receipt", "BP": "Bank Payment", "EX": "Expense", "JV": "Journal", "SO": "Sale Order",
}
STOCK_TYPES = {"OS", "PU", "PR", "SL", "SR", "TR"}

ALL_RIGHTS = ["dashboard", "sales", "purchases", "transfers", "payments", "expenses", "items", "rates",
              "costs", "reports", "users", "ai_inbox"]
AGENT_RIGHTS = ["read_items", "read_stock", "read_rates", "request_order", "request_transfer", "create_task"]
AGENT_DENIED = ["post_vouchers", "change_rates", "see_costs", "read_ledgers", "manage_users"]


class RightsError(PermissionError):
    pass


def today() -> str:
    return date.today().isoformat()


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


class TijarahERP:
    """The full ERP. Also implements Rahbar's `ERPConnector` interface."""

    name = "TijarahOS ERP (Al Majeed Traders edition)"
    full = True
    AGENT = "rahbar"

    def __init__(self, slug: str, path: Path | None = None):
        from .tijarah_seed import build
        self.slug = slug
        self.path = path or DB_DIR / f"{slug}-tijarah.db"
        if not self.path.exists():
            build(self.path)
        self._lock = threading.RLock()
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row

    # ------------------------------------------------------------ helpers
    def _q(self, sql: str, args=()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._db.execute(sql, args).fetchall()]

    def _one(self, sql: str, args=()):
        rows = self._q(sql, args)
        return rows[0] if rows else None

    def _x(self, sql: str, args=()):
        with self._lock:
            cur = self._db.execute(sql, args)
            self._db.commit()
            return cur

    def user(self, user_id: str) -> dict:
        u = self._one("SELECT * FROM users WHERE id = ?", (user_id,))
        if not u:
            raise RightsError(f"Unknown user {user_id}.")
        u["rights"] = json.loads(u["rights"])
        return u

    def need(self, user_id: str, right: str):
        if right not in self.user(user_id)["rights"]:
            self.log(user_id, "blocked", f"Tried '{right}' without the right")
            raise RightsError(f"{self.user(user_id)['name']} does not have the '{right}' right.")

    def log(self, user_id: str, action: str, detail: str):
        self._x("INSERT INTO userlog VALUES (?,?,?,?)", (now(), user_id, action, detail[:300]))

    def users(self) -> list[dict]:
        rows = self._q("SELECT * FROM users ORDER BY is_agent, role, name")
        for r in rows:
            r["rights"] = json.loads(r["rights"])
            if r["is_agent"]:
                r["denied"] = AGENT_DENIED
        return rows

    def userlog(self, limit: int = 100, user_id: str | None = None) -> list[dict]:
        if user_id:
            return self._q("""SELECT l.*, u.name AS user FROM userlog l JOIN users u ON u.id = l.user_id
                              WHERE l.user_id = ? ORDER BY l.rowid DESC LIMIT ?""", (user_id, limit))
        return self._q("""SELECT l.*, u.name AS user FROM userlog l JOIN users u ON u.id = l.user_id
                          ORDER BY l.rowid DESC LIMIT ?""", (limit,))

    # ------------------------------------------------------------ masters
    def branches(self) -> list[dict]:
        return self._q("SELECT * FROM branches ORDER BY is_head DESC, rowid")

    def branch_name(self, bid: str) -> str:
        b = self._one("SELECT name_en FROM branches WHERE id = ?", (bid,))
        return b["name_en"] if b else bid

    def companies(self) -> list[dict]:
        return self._q("SELECT * FROM companies ORDER BY name")

    def parties(self, branch_id: str | None = None, kind: str | None = None) -> list[dict]:
        sql, args = "SELECT * FROM parties WHERE 1=1", []
        if branch_id:
            sql += " AND branch_id = ?"; args.append(branch_id)
        if kind:
            sql += " AND kind = ?"; args.append(kind)
        rows = self._q(sql + " ORDER BY name", args)
        bal = {r["account"]: r["b"] for r in self._q(
            "SELECT account, SUM(debit - credit) AS b FROM postings WHERE account LIKE 'party:%' GROUP BY account")}
        for r in rows:
            r["balance"] = round(bal.get(f"party:{r['id']}", 0))
        return rows

    def accounts(self, branch_id: str | None = None) -> list[dict]:
        rows = self._q("SELECT * FROM accounts" + (" WHERE branch_id = ?" if branch_id else "") + " ORDER BY branch_id, kind DESC, name",
                       (branch_id,) if branch_id else ())
        bal = {r["account"]: r["b"] for r in self._q(
            "SELECT account, SUM(debit - credit) AS b FROM postings WHERE account LIKE 'acct:%' GROUP BY account")}
        for r in rows:
            r["balance"] = round(bal.get(f"acct:{r['id']}", 0))
        return rows

    def item_name(self, item: dict) -> str:
        return f'{item["brand"]} {item["model"]} {item["size"]}'.strip()

    def items(self, branch_id: str | None = None) -> list[dict]:
        """Items with stock per branch, average cost and value. For staff screens."""
        rows = self._q("""SELECT i.*, c.name AS brand, c.tier, c.origin FROM items i JOIN companies c ON c.id = i.company_id
                          WHERE i.active = 1 ORDER BY i.category, i.size, c.name, i.model""")
        stock, value = {}, {}
        for m in self._q("SELECT item_id, branch_id, SUM(qty) AS q, SUM(qty * cost) AS v FROM moves GROUP BY item_id, branch_id"):
            stock.setdefault(m["item_id"], {})[m["branch_id"]] = m["q"]
            value.setdefault(m["item_id"], {})[m["branch_id"]] = m["v"]
        last = {r["item_id"]: r["rate"] for r in self._q("""
            SELECT l.item_id, l.rate FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id
            WHERE v.vtype = 'PU' AND v.status = 'posted' AND l.rowid IN (
              SELECT MAX(l2.rowid) FROM voucher_lines l2 JOIN vouchers v2 ON v2.id = l2.voucher_id
              WHERE v2.vtype = 'PU' AND v2.status = 'posted' GROUP BY l2.item_id)""")}
        for r in rows:
            r["keys"], r["attrs"] = json.loads(r["keys"]), json.loads(r["attrs"])
            r["name"] = self.item_name(r)
            r["stock"] = {k: v for k, v in stock.get(r["id"], {}).items() if v}
            r["total"] = sum(r["stock"].values())
            vals = value.get(r["id"], {})
            v_all = sum(vals.values())
            r["avg_cost"] = round(v_all / r["total"]) if r["total"] > 0 else round(last.get(r["id"]) or 0)
            r["value"] = round(v_all)
            r["last_purchase"] = last.get(r["id"])
            if branch_id:
                r["branch_qty"] = r["stock"].get(branch_id, 0)
        return rows

    def avg_cost(self, item_id: str, branch_id: str) -> float:
        r = self._one("SELECT SUM(qty) AS q, SUM(qty * cost) AS v FROM moves WHERE item_id = ? AND branch_id = ?",
                      (item_id, branch_id))
        if r and r["q"] and r["q"] > 0:
            return r["v"] / r["q"]
        r = self._one("SELECT SUM(qty) AS q, SUM(qty * cost) AS v FROM moves WHERE item_id = ? AND qty > 0", (item_id,))
        return (r["v"] / r["q"]) if r and r["q"] else 0.0

    def qty(self, item_id: str, branch_id: str) -> int:
        r = self._one("SELECT COALESCE(SUM(qty), 0) AS q FROM moves WHERE item_id = ? AND branch_id = ?", (item_id, branch_id))
        return int(r["q"])

    def set_rate(self, product_id: str, rate: float, user_id: str = "owner") -> dict:
        self.need(user_id, "rates")
        if rate <= 0:
            raise ValueError("Rate must be more than zero.")
        old = self._one("SELECT sale_rate FROM items WHERE id = ?", (product_id,))
        if not old:
            raise KeyError(product_id)
        self._x("UPDATE items SET sale_rate = ? WHERE id = ?", (rate, product_id))
        self._x("INSERT INTO rate_history VALUES (?,?,?,?,?)", (product_id, now(), old["sale_rate"], rate, user_id))
        self.log(user_id, "rate changed", f"{product_id}: {old['sale_rate']:,.0f} to {rate:,.0f}")
        return {"id": product_id, "old_rate": old["sale_rate"], "new_rate": rate}

    # ------------------------------------------------------------ vouchers
    def _next_no(self, branch_id: str, vtype: str) -> int:
        # One number series per voucher type across the group, so a code like SL-120 is never ambiguous.
        r = self._one("SELECT COALESCE(MAX(vno), 0) AS n FROM vouchers WHERE vtype = ?", (vtype,))
        return r["n"] + 1

    def create_voucher(self, user_id: str, vtype: str, branch_id: str, lines: list[dict] | None = None,
                       party_id: int | None = None, to_branch_id: str | None = None, account_id: str | None = None,
                       paid: float = 0, amount: float = 0, head: str = "", note: str = "", vdate: str | None = None,
                       status: str = "posted", source: str = "erp", ref: str = "", check_rights: bool = True) -> dict:
        """Validate, save and (if status is 'posted') post a voucher. Raises ValueError with a plain message."""
        if vtype not in VTYPES:
            raise ValueError("Unknown voucher type.")
        right = {"SL": "sales", "SR": "sales", "SO": "sales", "PU": "purchases", "PR": "purchases", "TR": "transfers",
                 "OS": "items", "CR": "payments", "CP": "payments", "BR": "payments", "BP": "payments",
                 "EX": "expenses", "JV": "payments"}[vtype]
        if check_rights:
            self.need(user_id, right)
        branches = {b["id"]: b for b in self.branches()}
        if branch_id not in branches:
            raise ValueError("Choose a branch.")
        lines = [l for l in (lines or []) if l.get("item_id")]
        vdate = vdate or today()
        if vtype in STOCK_TYPES or vtype == "SO":
            if not lines:
                raise ValueError("Add at least one item.")
            for l in lines:
                l["qty"] = int(l.get("qty") or 0)
                if l["qty"] <= 0:
                    raise ValueError("Every line needs a quantity of at least 1.")
                if not self._one("SELECT id FROM items WHERE id = ?", (l["item_id"],)):
                    raise ValueError(f"Unknown item {l['item_id']}.")
        if vtype == "TR":
            if to_branch_id not in branches or to_branch_id == branch_id:
                raise ValueError("Choose the branch the stock goes to.")
        if vtype in ("SL", "SR", "PU", "PR") and party_id:
            p = self._one("SELECT * FROM parties WHERE id = ?", (party_id,))
            if not p or p["branch_id"] != branch_id:
                raise ValueError("That party belongs to another branch.")
        if vtype in ("CR", "CP", "BR", "BP", "EX") and (amount or 0) <= 0:
            raise ValueError("Enter an amount.")
        if vtype in ("CR", "CP", "BR", "BP") and not party_id:
            raise ValueError("Choose a customer or supplier.")
        if account_id:
            a = self._one("SELECT * FROM accounts WHERE id = ?", (account_id,))
            if not a or a["branch_id"] != branch_id:
                raise ValueError("That cash or bank account belongs to another branch.")
        if vtype in ("CR", "CP", "BR", "BP", "EX") and not account_id:
            raise ValueError("Choose a cash or bank account.")
        # Stock check for everything that takes stock out.
        if status == "posted" and vtype in ("SL", "PR", "TR"):
            need: dict[str, int] = {}
            for l in lines:
                need[l["item_id"]] = need.get(l["item_id"], 0) + l["qty"]
            for item_id, q in need.items():
                have = self.qty(item_id, branch_id)
                if have < q:
                    it = self._item(item_id)
                    raise ValueError(f"{self.item_name(it)}: only {have} in stock at {branches[branch_id]['name_en']}.")
        for l in lines:
            if l.get("rate") in (None, ""):
                it = self._item(l["item_id"])
                l["rate"] = it["sale_rate"] if vtype in ("SL", "SR", "SO") else round(self.avg_cost(l["item_id"], branch_id))
            l["rate"] = float(l["rate"])
        total = round(sum(l["qty"] * l["rate"] for l in lines), 2) if lines else round(float(amount), 2)
        paid = round(float(paid or 0), 2)
        if vtype in ("SL", "PU") and paid > total + 0.01:
            raise ValueError("Paid amount is more than the bill.")
        if vtype in ("SL", "PU") and paid > 0 and not account_id:
            raise ValueError("Choose where the payment goes: cash or bank.")
        if vtype in ("SL", "SR", "PU", "PR") and not party_id and paid + 0.01 < total:
            raise ValueError("A walk-in customer must pay in full. Choose a credit customer for udhar.")
        with self._lock:
            cur = self._db.execute(
                """INSERT INTO vouchers (branch_id, vtype, vno, date, party_id, to_branch_id, account_id, paid, head,
                   amount, note, status, created_by, created_at, source, ref) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (branch_id, vtype, self._next_no(branch_id, vtype), vdate, party_id, to_branch_id, account_id, paid, head,
                 total, note[:300], status, user_id, now(), source, ref))
            vid = cur.lastrowid
            for l in lines:
                self._db.execute("INSERT INTO voucher_lines VALUES (?,?,?,?,?)", (vid, l["item_id"], l["qty"], l["rate"], None))
            if status == "posted":
                self._post(vid)
            self._db.commit()
        v = self.voucher(vid)
        self.log(user_id, "voucher " + ("posted" if status == "posted" else status),
                 f"{v['code']} {branches[branch_id]['name_en']}, {v['amount']:,.0f}")
        return v

    def _item(self, item_id: str) -> dict:
        return self._one("""SELECT i.*, c.name AS brand FROM items i JOIN companies c ON c.id = i.company_id
                            WHERE i.id = ?""", (item_id,))

    def _post(self, vid: int):
        """Write postings and stock moves for one voucher. Caller holds the lock."""
        v = dict(self._db.execute("SELECT * FROM vouchers WHERE id = ?", (vid,)).fetchone())
        lines = [dict(r) for r in self._db.execute("SELECT rowid, * FROM voucher_lines WHERE voucher_id = ?", (vid,))]
        b, d, t = v["branch_id"], v["date"], v["vtype"]
        party = f"party:{v['party_id']}" if v["party_id"] else None
        acct = f"acct:{v['account_id']}" if v["account_id"] else None
        P, M = [], []

        def post(branch, account, dr=0.0, cr=0.0):
            if dr or cr:
                P.append((vid, branch, d, account, round(dr, 2), round(cr, 2)))

        def cost_of(item_id, branch):
            r = self._db.execute("SELECT SUM(qty) AS q, SUM(qty * cost) AS v FROM moves WHERE item_id = ? AND branch_id = ?",
                                 (item_id, branch)).fetchone()
            if r["q"] and r["q"] > 0:
                return r["v"] / r["q"]
            r = self._db.execute("SELECT SUM(qty) AS q, SUM(qty * cost) AS v FROM moves WHERE item_id = ? AND qty > 0",
                                 (item_id,)).fetchone()
            return (r["v"] / r["q"]) if r["q"] else 0.0

        total = v["amount"]
        if t in ("OS", "PU", "SR"):
            for l in lines:
                c = l["rate"] if t in ("OS", "PU") else cost_of(l["item_id"], b)
                M.append((vid, b, d, l["item_id"], l["qty"], c))
                self._db.execute("UPDATE voucher_lines SET cost = ? WHERE rowid = ?", (c, l["rowid"]))
        if t in ("SL", "PR", "TR"):
            for l in lines:
                c = cost_of(l["item_id"], b)
                M.append((vid, b, d, l["item_id"], -l["qty"], c))
                if t == "TR":
                    M.append((vid, v["to_branch_id"], d, l["item_id"], l["qty"], c))
                self._db.execute("UPDATE voucher_lines SET cost = ? WHERE rowid = ?", (c, l["rowid"]))
        stock_value = sum(m[4] * m[5] for m in M if m[1] == b)  # signed, for this branch

        if t == "OS":
            post(b, "stock", dr=total); post(b, "equity", cr=total)
        elif t == "PU":
            post(b, "stock", dr=total); post(b, party or "cashpurchase", cr=total)
            if v["paid"]:
                post(b, party or "cashpurchase", dr=v["paid"]); post(b, acct, cr=v["paid"])
        elif t == "PR":
            out_value = -stock_value
            post(b, party or "cashpurchase", dr=total); post(b, "stock", cr=out_value)
            diff = total - out_value
            post(b, "purchase_variance", cr=max(diff, 0), dr=max(-diff, 0))
        elif t == "SL":
            cust = party or "walkin"
            post(b, cust, dr=total); post(b, "sales", cr=total)
            if v["paid"]:
                post(b, acct, dr=v["paid"]); post(b, cust, cr=v["paid"])
            post(b, "cogs", dr=-stock_value); post(b, "stock", cr=-stock_value)
        elif t == "SR":
            cust = party or "walkin"
            post(b, "sales_returns", dr=total); post(b, cust, cr=total)
            if v["paid"]:
                post(b, cust, dr=v["paid"]); post(b, acct, cr=v["paid"])
            post(b, "stock", dr=stock_value); post(b, "cogs", cr=stock_value)
        elif t == "TR":
            val = -stock_value
            to = v["to_branch_id"]
            post(b, f"due_from:{to}", dr=val); post(b, "stock", cr=val)
            post(to, "stock", dr=val); post(to, f"due_to:{b}", cr=val)
        elif t in ("CR", "BR"):
            post(b, acct, dr=total); post(b, party, cr=total)
        elif t in ("CP", "BP"):
            post(b, party, dr=total); post(b, acct, cr=total)
        elif t == "EX":
            post(b, f"expense:{v['head'] or 'General'}", dr=total); post(b, acct, cr=total)
        self._db.executemany("INSERT INTO moves VALUES (?,?,?,?,?,?)", M)
        self._db.executemany("INSERT INTO postings VALUES (?,?,?,?,?,?)", P)

    def voucher(self, vid: int) -> dict:
        v = self._one("""SELECT v.*, p.name AS party, a.name AS account, b.name_en AS branch, tb.name_en AS to_branch,
                                u.name AS created_by_name
                         FROM vouchers v LEFT JOIN parties p ON p.id = v.party_id LEFT JOIN accounts a ON a.id = v.account_id
                         LEFT JOIN branches b ON b.id = v.branch_id LEFT JOIN branches tb ON tb.id = v.to_branch_id
                         LEFT JOIN users u ON u.id = v.created_by WHERE v.id = ?""", (vid,))
        if not v:
            raise KeyError(vid)
        v["code"] = f"{v['vtype']}-{v['vno']}"
        v["type_name"] = VTYPES[v["vtype"]]
        v["lines"] = self._q("""SELECT l.item_id, c.name || ' ' || i.model || ' ' || i.size AS name, l.qty, l.rate,
                                       l.qty * l.rate AS amount, l.cost FROM voucher_lines l
                                JOIN items i ON i.id = l.item_id JOIN companies c ON c.id = i.company_id
                                WHERE l.voucher_id = ?""", (vid,))
        return v

    def vouchers(self, limit: int = 50, branch_id: str | None = None, vtype: str | None = None,
                 status: str | None = None, source: str | None = None) -> list[dict]:
        sql, args = "SELECT id FROM vouchers WHERE 1=1", []
        for col, val in (("branch_id", branch_id), ("vtype", vtype), ("status", status), ("source", source)):
            if val:
                sql += f" AND {col} = ?"; args.append(val)
        ids = [r["id"] for r in self._q(sql + " ORDER BY date DESC, id DESC LIMIT ?", args + [limit])]
        return [self.voucher(i) for i in ids]

    # ------------------------------------------------------------ AI inbox (requests from Rahbar)
    def approve(self, vid: int, user_id: str = "owner", paid: float | None = None, account_id: str | None = None,
                party_id: int | None = None) -> dict:
        """Turn a request from Rahbar into a posted voucher: a sale order becomes a sales invoice,
        a transfer request becomes a stock transfer."""
        self.need(user_id, "ai_inbox")
        v = self.voucher(vid)
        if v["status"] != "requested":
            raise ValueError("This request has already been handled.")
        lines = [{"item_id": l["item_id"], "qty": l["qty"], "rate": l["rate"]} for l in v["lines"]]
        if v["vtype"] == "SO":
            total = sum(l["qty"] * l["rate"] for l in lines)
            if account_id is None:
                account_id = self._one("SELECT id FROM accounts WHERE branch_id = ? AND kind = 'cash'", (v["branch_id"],))["id"]
            new = self.create_voucher(user_id, "SL", v["branch_id"], lines, party_id=party_id, account_id=account_id,
                                      paid=total if paid is None else paid, note=f"From Rahbar order {v['code']}",
                                      source="rahbar", ref=v["code"])
        elif v["vtype"] == "TR":
            new = self.create_voucher(user_id, "TR", v["branch_id"], lines, to_branch_id=v["to_branch_id"],
                                      note=f"Approved {'smart action' if v['source'] == 'smart' else 'Rahbar request'} {v['code']}",
                                      source=v["source"], ref=v["code"])
        elif v["vtype"] == "PU":
            # A smart reorder becomes a purchase invoice on the supplier's credit.
            new = self.create_voucher(user_id, "PU", v["branch_id"], lines, party_id=v["party_id"],
                                      note=f"From smart reorder {v['code']}", source="smart", ref=v["code"])
        else:
            raise ValueError("Nothing to approve.")
        self._x("UPDATE vouchers SET status = 'approved', ref = ? WHERE id = ?", (new["code"], vid))
        self._x("UPDATE tasks SET status = 'closed' WHERE voucher_id = ?", (vid,))
        self.log(user_id, "approved smart action" if v["source"] == "smart" else "approved AI request",
                 f"{v['code']} became {new['code']}")
        return new

    def reject(self, vid: int, user_id: str = "owner", reason: str = "") -> dict:
        self.need(user_id, "ai_inbox")
        v = self.voucher(vid)
        if v["status"] != "requested":
            raise ValueError("This request has already been handled.")
        self._x("UPDATE vouchers SET status = 'rejected', note = note || ? WHERE id = ?", (f" | Rejected: {reason}"[:120], vid))
        self._x("UPDATE tasks SET status = 'closed' WHERE voucher_id = ?", (vid,))
        self.log(user_id, "rejected AI request", f"{v['code']} {reason}")
        return self.voucher(vid)

    # ------------------------------------------------------------ smart actions (suggested by insights, decided by staff)
    def smart_reorder(self, user_id: str, supplier_id: int, lines: list[dict]) -> dict:
        """Turn reorder suggestions into one purchase order at the head office. Stock arrives only on approval."""
        self.need(user_id, "purchases")
        head = self._one("SELECT id FROM branches WHERE is_head = 1")["id"]
        v = self.create_voucher(user_id, "PU", head, lines, party_id=supplier_id, status="requested", source="smart",
                                note="Smart reorder: sales speed, stock cover and what customers asked Rahbar for")
        return v

    def smart_transfer(self, user_id: str, item_id: str, from_branch: str, to_branch: str, qty: int) -> dict:
        """Move idle stock to the shop that is selling it."""
        self.need(user_id, "transfers")
        if self.qty(item_id, from_branch) < int(qty):
            raise ValueError(f"Only {self.qty(item_id, from_branch)} in stock at {self.branch_name(from_branch)}.")
        return self.create_voucher(user_id, "TR", from_branch, [{"item_id": item_id, "qty": qty}], to_branch_id=to_branch,
                                   status="requested", source="smart",
                                   note="Smart rebalance: idle at one shop, running out at another")

    def remind(self, user_id: str, party_id: int, language: str) -> dict:
        """Record that a reminder went to a customer. The owner sends it from his own WhatsApp."""
        self.need(user_id, "payments")
        p = self._one("SELECT * FROM parties WHERE id = ? AND kind = 'customer'", (party_id,))
        if not p:
            raise KeyError(party_id)
        self.log(user_id, "udhar reminder", f"{p['name']} ({self.branch_name(p['branch_id'])}), {language}")
        return {"ok": True, "party": p["name"]}

    # ------------------------------------------------------------ reports
    def _bal(self, branch_id: str | None, like: str, upto: str | None = None) -> float:
        sql, args = "SELECT COALESCE(SUM(debit - credit), 0) AS b FROM postings WHERE account LIKE ?", [like]
        if branch_id:
            sql += " AND branch_id = ?"; args.append(branch_id)
        if upto:
            sql += " AND date <= ?"; args.append(upto)
        return self._one(sql, args)["b"]

    def position(self, branch_id: str) -> dict:
        """Your position = receivable + stock + cash + banks - payable."""
        party_bal = self._q("""SELECT p.kind, SUM(x.debit - x.credit) AS b FROM postings x
                               JOIN parties p ON 'party:' || p.id = x.account
                               WHERE x.branch_id = ? GROUP BY p.kind""", (branch_id,))
        pb = {r["kind"]: r["b"] for r in party_bal}
        due_from = self._bal(branch_id, "due_from:%")
        due_to = -self._bal(branch_id, "due_to:%")
        receivable = (pb.get("customer") or 0) + due_from
        payable = -(pb.get("supplier") or 0) + due_to
        accts = self._q("""SELECT a.kind, SUM(x.debit - x.credit) AS b FROM postings x JOIN accounts a ON 'acct:' || a.id = x.account
                           WHERE x.branch_id = ? GROUP BY a.kind""", (branch_id,))
        ab = {r["kind"]: r["b"] for r in accts}
        stock = self._bal(branch_id, "stock")
        out = {"branch_id": branch_id, "branch": self.branch_name(branch_id), "receivable": receivable, "stock": stock,
               "cash": ab.get("cash") or 0, "banks": ab.get("bank") or 0, "payable": payable,
               "due_from_branches": due_from, "due_to_head": due_to}
        out["position"] = out["receivable"] + out["stock"] + out["cash"] + out["banks"] - out["payable"]
        return {k: (round(v) if isinstance(v, float) else v) for k, v in out.items()}

    def profit(self, branch_id: str | None, start: str, end: str) -> dict:
        def s(like):
            sql, args = "SELECT COALESCE(SUM(debit - credit), 0) AS b FROM postings WHERE account LIKE ? AND date BETWEEN ? AND ?", [like, start, end]
            if branch_id:
                sql += " AND branch_id = ?"; args.append(branch_id)
            return self._one(sql, args)["b"]
        sales = -s("sales") - s("sales_returns")
        cogs = s("cogs")
        exp_rows = self._q("SELECT account, SUM(debit - credit) AS b FROM postings WHERE account LIKE 'expense:%' AND date BETWEEN ? AND ?"
                           + (" AND branch_id = ?" if branch_id else "") + " GROUP BY account ORDER BY b DESC",
                           [start, end] + ([branch_id] if branch_id else []))
        expenses = {r["account"].split(":", 1)[1]: round(r["b"]) for r in exp_rows}
        gross = sales - cogs
        return {"sales": round(sales), "cogs": round(cogs), "gross": round(gross),
                "margin": round(100 * gross / sales, 1) if sales else 0, "expenses": expenses,
                "expense_total": round(sum(expenses.values())), "net": round(gross - sum(expenses.values())),
                "start": start, "end": end}

    def dashboard(self, branch_id: str | None = None) -> dict:
        bl = [b for b in self.branches() if not branch_id or b["id"] == branch_id]
        rows = [self.position(b["id"]) for b in bl]
        total = {k: sum(r[k] for r in rows) for k in ("receivable", "stock", "cash", "banks", "payable", "position")}
        if not branch_id:
            # Money branches owe the head office cancels out across the group.
            inter = sum(r["due_from_branches"] for r in rows)
            total["receivable"] -= inter
            total["payable"] -= inter
        t = today()
        m0 = t[:8] + "01"
        sales_days = self._q("""SELECT date, SUM(amount) AS v FROM vouchers WHERE vtype = 'SL' AND status = 'posted'
                                AND date >= date(?, '-29 day')""" + (" AND branch_id = ?" if branch_id else "") +
                             " GROUP BY date ORDER BY date", [t] + ([branch_id] if branch_id else []))
        items = self.items()
        low = [{"id": i["id"], "name": i["name"], "total": i["total"], "reorder": i["reorder_level"]}
               for i in items if i["total"] < i["reorder_level"]]
        return {
            "branches": rows, "total": total,
            "today": self._one("SELECT COALESCE(SUM(amount), 0) AS v, COUNT(*) AS n FROM vouchers WHERE vtype = 'SL' AND status = 'posted' AND date = ?"
                               + (" AND branch_id = ?" if branch_id else ""), [t] + ([branch_id] if branch_id else [])),
            "month": self.profit(branch_id, m0, t),
            "sales_days": sales_days,
            "low_stock": low[:12], "low_count": len(low),
            "ai": self.ai_summary(),
        }

    def ai_summary(self) -> dict:
        req = self._q("SELECT vtype, COUNT(*) AS n FROM vouchers WHERE source = 'rahbar' AND status = 'requested' GROUP BY vtype")
        r = {x["vtype"]: x["n"] for x in req}
        conv = self._q("SELECT COUNT(*) AS n, COALESCE(SUM(amount), 0) AS v FROM vouchers WHERE vtype = 'SL' AND source = 'rahbar' AND status = 'posted'")[0]
        return {"orders": r.get("SO", 0), "transfers": r.get("TR", 0),
                "tasks": self._one("SELECT COUNT(*) AS n FROM tasks WHERE status = 'open'")["n"],
                "sales_from_ai": conv["n"], "sales_from_ai_value": round(conv["v"])}

    def ledger(self, account: str, branch_id: str | None = None, start: str = "2000-01-01", end: str = "2999-12-31") -> dict:
        args = [account]
        bq = " AND x.branch_id = ?" if branch_id else ""
        if branch_id:
            args.append(branch_id)
        opening = self._one(f"SELECT COALESCE(SUM(x.debit - x.credit), 0) AS b FROM postings x WHERE x.account = ?{bq} AND x.date < ?",
                            args + [start])["b"]
        rows = self._q(f"""SELECT x.date, x.debit, x.credit, v.id AS voucher_id, v.vtype || '-' || v.vno AS code, v.note,
                                  b.name_en AS branch FROM postings x JOIN vouchers v ON v.id = x.voucher_id
                           JOIN branches b ON b.id = x.branch_id
                           WHERE x.account = ?{bq} AND x.date BETWEEN ? AND ? ORDER BY x.date, v.id""", args + [start, end])
        run = opening
        for r in rows:
            run += r["debit"] - r["credit"]
            r["balance"] = round(run)
        return {"account": account, "opening": round(opening), "rows": rows, "closing": round(run)}

    def cashbook(self, branch_id: str, day: str | None = None) -> dict:
        day = day or today()
        accts = self.accounts(branch_id)
        out = []
        for a in accts:
            led = self.ledger(f"acct:{a['id']}", branch_id, day, day)
            out.append({"account": a["name"], "kind": a["kind"], **led})
        return {"date": day, "accounts": out}

    def stock_report(self, branch_id: str | None = None) -> list[dict]:
        rows = self.items()
        if branch_id:
            for r in rows:
                q = r["stock"].get(branch_id, 0)
                r["qty"] = q
                r["branch_value"] = round(q * self.avg_cost(r["id"], branch_id)) if q else 0
        return rows

    def aging(self, branch_id: str) -> list[dict]:
        out = []
        t = date.today()
        for p in self.parties(branch_id, "customer"):
            if p["balance"] <= 0:
                continue
            sales = self._q("""SELECT date, amount - paid AS due FROM vouchers WHERE party_id = ? AND vtype = 'SL'
                               AND status = 'posted' ORDER BY date DESC""", (p["id"],))
            left, buckets = p["balance"], {"0-30": 0, "31-60": 0, "61-90": 0, "90+": 0}
            for s in sales:
                if left <= 0:
                    break
                part = min(left, s["due"])
                days = (t - date.fromisoformat(s["date"])).days
                k = "0-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "90+"
                buckets[k] += part
                left -= part
            buckets["90+"] += max(left, 0)
            out.append({"party": p["name"], "balance": p["balance"], **{k: round(v) for k, v in buckets.items()}})
        return sorted(out, key=lambda r: -r["balance"])

    # ------------------------------------------------------------ Rahbar connector interface
    # Everything below is what the AI agent can reach. Each call checks the agent's rights.
    def products(self) -> list[dict]:
        self.need(self.AGENT, "read_items")
        out = []
        for i in self.items():
            out.append({"id": i["id"], "brand": i["brand"], "model": i["model"], "category": i["category"],
                        "variant": i["size"], "keys": i["keys"], "use": i["use"], "attrs": i["attrs"],
                        "sale_rate": i["sale_rate"], "tier": i["tier"], "origin": i["origin"],
                        "in_stock_total": i["total"]})
        return out

    def stock(self, product_id: str) -> dict[str, int]:
        self.need(self.AGENT, "read_stock")
        return {r["branch_id"]: int(r["q"]) for r in self._q(
            "SELECT branch_id, SUM(qty) AS q FROM moves WHERE item_id = ? GROUP BY branch_id", (product_id,))}

    def default_branch(self) -> str:
        return self._one("SELECT id FROM branches WHERE kind = 'retail' ORDER BY rowid LIMIT 1")["id"]

    def request_order(self, product_id: str, qty: int, branch_id: str, language: str, note: str = "") -> dict:
        """A customer wants to buy. Creates a sale order for staff to confirm; stock does not move yet."""
        self.need(self.AGENT, "request_order")
        v = self.create_voucher(self.AGENT, "SO", branch_id, [{"item_id": product_id, "qty": qty}], status="requested",
                                source="rahbar", note=note or "Customer order through Rahbar", check_rights=False)
        self._task(v, "order", f"Order {v['code']}: {qty} x {v['lines'][0]['name']}",
                   f"Customer wants {qty} x {v['lines'][0]['name']} at {v['branch']}. Total {v['amount']:,.0f}. Confirm and post the sales invoice.",
                   language)
        return {"order": v["code"], "voucher_id": v["id"], "branch": v["branch"], "item": v["lines"][0]["name"],
                "qty": qty, "rate": v["lines"][0]["rate"], "total": v["amount"]}

    def request_transfer(self, product_id: str, from_branch: str, to_branch: str, qty: int, language: str) -> dict:
        self.need(self.AGENT, "request_transfer")
        v = self.create_voucher(self.AGENT, "TR", from_branch, [{"item_id": product_id, "qty": qty}], to_branch_id=to_branch,
                                status="requested", source="rahbar", note="Requested by a customer through Rahbar",
                                check_rights=False)
        self._task(v, "transfer", f"Transfer {qty} x {v['lines'][0]['name']}",
                   f"From {v['branch']} to {v['to_branch']}, requested by a customer through Rahbar.", language)
        return {"request": v["code"], "voucher_id": v["id"], "from": v["branch"], "to": v["to_branch"]}

    def _task(self, v: dict, type: str, title: str, detail: str, language: str) -> dict:
        tid = f"TSK-{self._one('SELECT COUNT(*) + 101 AS n FROM tasks')['n']}"
        task = {"id": tid, "created": now(), "type": type, "title": title, "detail": detail[:500], "language": language,
                "status": "open", "source": "Rahbar", "branch_id": v["branch_id"] if v else None,
                "voucher_id": v["id"] if v else None}
        self._x("INSERT INTO tasks VALUES (:id,:created,:type,:title,:detail,:language,:status,:source,:branch_id,:voucher_id)", task)
        return task

    def create_task(self, type: str, title: str, detail: str, language: str) -> dict:
        self.need(self.AGENT, "create_task")
        if type == "transfer":
            # Older call shape from the agent's transfer tool: detail carries the ids.
            pass
        task = self._task(None, type, title, detail, language)
        self.log(self.AGENT, "task created", f"{task['id']} {title}")
        return task

    def tasks(self, limit: int = 20) -> list[dict]:
        return self._q("SELECT * FROM tasks ORDER BY created DESC, rowid DESC LIMIT ?", (limit,))

    def close_task(self, task_id: str) -> bool:
        if not self._one("SELECT id FROM tasks WHERE id = ?", (task_id,)):
            return False
        self._x("UPDATE tasks SET status = 'closed' WHERE id = ?", (task_id,))
        self.log("owner", "task closed", task_id)
        return True

    def log_demand(self, session: str, query_key: str, category: str, results: int, in_stock: bool) -> None:
        self._x("INSERT INTO demand VALUES (?,?,?,?,?,?)", (now(), session[:8], query_key, category, results, int(in_stock)))

    def demand(self) -> list[dict]:
        return self._q("""SELECT query_key, category, COUNT(*) AS asks, MAX(in_stock) AS in_stock, MAX(results) AS results
                          FROM demand GROUP BY query_key, category ORDER BY asks DESC LIMIT 12""")

    # Back-office methods kept for the old screen and API.
    def stock_table(self) -> list[dict]:
        return [{"id": i["id"], "brand": i["brand"], "model": i["model"], "category": i["category"], "variant": i["size"],
                 "tier": i["tier"], "sale_rate": i["sale_rate"], "cost_rate": i["avg_cost"], "reorder_level": i["reorder_level"],
                 "stock": i["stock"], "total": i["total"]} for i in self.items()]

    def summary(self) -> dict:
        d = self.dashboard()
        items = self.items()
        return {"products": len(items), "units": sum(i["total"] for i in items),
                "stock_value_cost": d["total"]["stock"],
                "stock_value_sale": round(sum(i["total"] * i["sale_rate"] for i in items)),
                "low_stock": d["low_count"], "open_tasks": d["ai"]["tasks"], "sales_today": d["today"]["v"]}

    def add_voucher(self, type: str, branch_id: str, lines: list[dict], to_branch_id: str | None = None, note: str = "") -> dict:
        vt = {"purchase": "PU", "sale": "SL", "transfer": "TR"}.get(type)
        if not vt:
            raise ValueError("Voucher type must be purchase, sale or transfer.")
        ls = [{"item_id": l["product_id"], "qty": l.get("qty"), "rate": l.get("rate")} for l in lines]
        if vt == "PU":
            sup = self._one("SELECT id FROM parties WHERE branch_id = ? AND kind = 'supplier'", (branch_id,))
            return self.create_voucher("owner", vt, branch_id, ls, party_id=sup["id"] if sup else None, note=note)
        if vt == "SL":
            cash = self._one("SELECT id FROM accounts WHERE branch_id = ? AND kind = 'cash'", (branch_id,))
            total = 0.0
            for l in ls:
                total += int(l["qty"] or 0) * float(l["rate"] or self._item(l["item_id"])["sale_rate"])
            return self.create_voucher("owner", vt, branch_id, ls, account_id=cash["id"], paid=total, note=note)
        return self.create_voucher("owner", vt, branch_id, ls, to_branch_id=to_branch_id, note=note)
