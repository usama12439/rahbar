"""The same API as server.py, without a web server, so the whole system can run inside a browser (Pyodide).

`dispatch(method, path, query, body, user)` returns (status, data). The live demo page calls it in place of
HTTP. Business logic is shared with server.py: this file only routes requests.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import asdict
from datetime import date

from . import business as bz
from .agent import RahbarAgent
from .tools import read_log

agent = RahbarAgent()
BOOKS = "al-majeed-tyres"


class HTTPError(Exception):
    def __init__(self, status: int, detail):
        self.status, self.detail = status, detail


def reset():
    """Drop open databases so the next call reads the files again (another tab may have written them)."""
    for b in list(bz._LOADED.values()):
        db = getattr(b.erp, "_db", None) if "erp" in b.__dict__ else None
        if db is not None:
            try:
                db.close()
            except Exception:
                pass
    bz._LOADED.clear()


def shift_dates(path: str):
    """Move the demo books forward so their last day is today. Called once, when the books are installed."""
    import sqlite3
    db = sqlite3.connect(path)
    last = db.execute("SELECT MAX(date) FROM vouchers").fetchone()[0]
    n = (date.today() - date.fromisoformat(last)).days if last else 0
    if n > 0:
        d = f"+{n} day"
        db.execute("UPDATE vouchers SET date = date(date, ?), created_at = date(substr(created_at, 1, 10), ?) || substr(created_at, 11)", (d, d))
        for t, c in (("postings", "date"), ("moves", "date")):
            db.execute(f"UPDATE {t} SET {c} = date({c}, ?)", (d,))
        for t, c in (("userlog", "time"), ("rate_history", "time"), ("tasks", "created"), ("demand", "time")):
            db.execute(f"UPDATE {t} SET {c} = date(substr({c}, 1, 10), ?) || substr({c}, 11)", (d,))
        db.execute("UPDATE userlog SET detail = 'Demo books moved forward to today' WHERE action = 'books opened'")
        db.commit()
    db.close()
    return n


def _biz(slug):
    try:
        return bz.load(slug)
    except KeyError:
        raise HTTPError(404, f"Unknown business '{slug}'")


def _books():
    e = _biz(BOOKS).erp
    if not getattr(e, "full", False):
        raise HTTPError(404, "The full ERP is not connected.")
    return e


def _run(fn, *a, **k):
    from .erp.tijarah import RightsError
    try:
        return fn(*a, **k)
    except RightsError as e:
        raise HTTPError(403, str(e))
    except ValueError as e:
        raise HTTPError(400, str(e))
    except KeyError:
        raise HTTPError(404, "Not found.")


def _num(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------- routes
def chat(q, b, u):
    msg = (b.get("message") or "").strip()
    sess = b.get("session") or ""
    if not msg or len(msg) > 1000 or not 4 <= len(sess) <= 64:
        raise HTTPError(422, "Message must be 1 to 1000 characters.")
    _biz(b.get("business") or BOOKS)
    return asdict(agent.chat(b.get("business") or BOOKS, sess, msg))


def businesses(q, b, u):
    out = []
    for slug in bz.available():
        x = bz.load(slug)
        p = x.profile
        out.append({"slug": slug, "name": p["name"], "industry": p["industry"], "city": p["city"],
                    "currency": p["currency"], "erp": p["erp"], "share_prices": p["policies"]["share_prices"],
                    "chips": p["chips"], "greeting": p["text"]["greet_hint"], "products": len(x.products()),
                    "branches": [br["name_en"] for br in x.erp.branches()]})
    return out


def meta(q, b, u):
    return {"engine": agent.engine, "businesses": bz.available(),
            "connectors": {s: bz.load(s).erp.name for s in bz.available()}}


def insights(q, b, u):
    slug = q.get("business") or BOOKS
    x = _biz(slug)
    turns = read_log(slug)
    demand = x.erp.demand()
    return {"conversations": len({r["session"] for r in turns}), "messages": len(turns),
            "answered_by_agent": sum(1 for r in turns if not r["handoff"]),
            "languages": Counter(r["language"] for r in turns), "tools": Counter(t for r in turns for t in r["tools"]),
            "tasks": x.erp.tasks(), "demand": demand, "reorder": [d for d in demand if not d["in_stock"]]}


def close_task(q, b, u, task_id):
    if not _biz(q.get("business") or BOOKS).erp.close_task(task_id):
        raise HTTPError(404, "task not found")
    return {"ok": True}


def books_meta(q, b, u):
    from .erp.tijarah import VTYPES
    from .erp.tijarah_seed import EXPENSE_HEADS
    e = _books()
    return {"name": "Al Majeed Traders", "erp": e.name, "user": _run(e.user, u), "branches": e.branches(),
            "accounts": e.accounts(), "parties": e.parties(), "companies": e.companies(), "vtypes": VTYPES,
            "expense_heads": [h[0] for h in EXPENSE_HEADS] + ["General"], "currency": "PKR"}


def books_items(q, b, u):
    e = _books()
    rows = e.items(q.get("branch") or None)
    if "costs" not in _run(e.user, u)["rights"]:
        for r in rows:
            for k in ("avg_cost", "value", "last_purchase"):
                r.pop(k, None)
    return rows


def books_set_rate(q, b, u, item_id):
    rate = _num(b.get("sale_rate"))
    if rate is None or not 0 < rate < 10_000_000:
        raise HTTPError(422, "Sale rate must be more than zero.")
    return _run(_books().set_rate, item_id, round(rate, 2), u)


def books_vouchers(q, b, u):
    return _books().vouchers(min(int(q.get("limit") or 60), 300), q.get("branch") or None, q.get("vtype") or None,
                             q.get("status") or None, q.get("source") or None)


def books_voucher(q, b, u, vid):
    return _run(_books().voucher, int(vid))


def books_post(q, b, u):
    lines = []
    for l in b.get("lines") or []:
        qty = int(_num(l.get("qty"), 0))
        if not 0 < qty < 10_000:
            raise HTTPError(422, "Every line needs a quantity of at least 1.")
        lines.append({"item_id": l.get("item_id"), "qty": qty, "rate": _num(l.get("rate"))})
    return _run(_books().create_voucher, u, b.get("vtype"), b.get("branch_id"), lines,
                party_id=b.get("party_id"), to_branch_id=b.get("to_branch_id"), account_id=b.get("account_id"),
                paid=_num(b.get("paid"), 0), amount=_num(b.get("amount"), 0), head=b.get("head") or "",
                note=(b.get("note") or "")[:300], vdate=b.get("date"))


def books_inbox(q, b, u):
    e = _books()
    return {"requests": e.vouchers(100, status="requested", source="rahbar"),
            "handled": e.vouchers(20, source="rahbar", status="approved") + e.vouchers(10, source="rahbar", status="rejected"),
            "tasks": e.tasks(60), "demand": e.demand(), "summary": e.ai_summary(),
            "conversations": read_log(BOOKS)[-40:][::-1]}


def books_approve(q, b, u, vid):
    return _run(_books().approve, int(vid), u, _num(b.get("paid")), b.get("account_id"), b.get("party_id"))


def books_reject(q, b, u, vid):
    return _run(_books().reject, int(vid), u, (b.get("reason") or "")[:120])


def books_close_task(q, b, u, task_id):
    if not _books().close_task(task_id):
        raise HTTPError(404, "task not found")
    return {"ok": True}


def books_profit(q, b, u):
    e = _books()
    s, t = q.get("start"), q.get("end")
    return {"group": e.profit(None, s, t),
            "branches": [{"branch_id": br["id"], "branch": br["name_en"], **e.profit(br["id"], s, t)} for br in e.branches()]}


def books_users(q, b, u):
    from .erp.tijarah import AGENT_DENIED
    return {"users": _books().users(), "agent_denied": AGENT_DENIED}


def smart(q, b, u):
    from .erp import insights as I
    e = _books()
    return {"brief": I.brief(e), "reorder": I.reorder(e), "rebalance": I.rebalance(e), "recovery": I.recovery(e),
            "lost": I.lost_sales(e), "queue": e.vouchers(60, status="requested", source="smart"),
            "done": e.vouchers(12, status="approved", source="smart") + e.vouchers(6, status="rejected", source="smart")}


def smart_reorder(q, b, u):
    lines = []
    for l in b.get("lines") or []:
        qty = int(_num(l.get("qty"), 0))
        if not 0 < qty < 10_000:
            raise HTTPError(422, "Every line needs a quantity of at least 1.")
        lines.append({"item_id": l.get("item_id"), "qty": qty, "rate": _num(l.get("rate"))})
    if not lines:
        raise HTTPError(422, "Pick at least one item.")
    sup = b.get("supplier_id")
    if not isinstance(sup, int):
        raise HTTPError(422, "Choose a supplier.")
    return _run(_books().smart_reorder, u, sup, lines)


def smart_transfer(q, b, u):
    qty = int(_num(b.get("qty"), 0))
    if not 0 < qty < 10_000:
        raise HTTPError(422, "Quantity must be at least 1.")
    return _run(_books().smart_transfer, u, b.get("item_id"), b.get("from"), b.get("to"), qty)


def smart_remind(q, b, u):
    pid = b.get("party_id")
    if not isinstance(pid, int):
        raise HTTPError(422, "Choose a customer.")
    return _run(_books().remind, u, pid, (b.get("language") or "en")[:10])


def books_ask(q, b, u):
    from .erp.ask import ask
    question = (b.get("q") or "").strip()
    if not 0 < len(question) <= 300:
        raise HTTPError(422, "Ask a question of up to 300 characters.")
    if "reports" not in _run(_books().user, u)["rights"]:
        raise HTTPError(403, "Asking the books needs the 'reports' right.")
    return ask(_books(), question, b.get("lang") or None)


def ask_suggestions(q, b, u):
    from .erp.ask import SUGGESTED
    return SUGGESTED


ROUTES = [
    ("GET", r"/api/books/smart", smart),
    ("POST", r"/api/books/smart/reorder", smart_reorder),
    ("POST", r"/api/books/smart/transfer", smart_transfer),
    ("POST", r"/api/books/smart/remind", smart_remind),
    ("POST", r"/api/books/ask", books_ask),
    ("GET", r"/api/books/ask/suggestions", ask_suggestions),
    ("POST", r"/api/chat", chat),
    ("GET", r"/api/businesses", businesses),
    ("GET", r"/api/meta", meta),
    ("GET", r"/api/insights", insights),
    ("POST", r"/api/tasks/(?P<task_id>[^/]+)/close", close_task),
    ("GET", r"/api/books/meta", books_meta),
    ("GET", r"/api/books/dashboard", lambda q, b, u: _books().dashboard(q.get("branch") or None)),
    ("GET", r"/api/books/items", books_items),
    ("PATCH", r"/api/books/items/(?P<item_id>[^/]+)", books_set_rate),
    ("GET", r"/api/books/vouchers", books_vouchers),
    ("GET", r"/api/books/vouchers/(?P<vid>\d+)", books_voucher),
    ("POST", r"/api/books/vouchers", books_post),
    ("GET", r"/api/books/inbox", books_inbox),
    ("POST", r"/api/books/inbox/(?P<vid>\d+)/approve", books_approve),
    ("POST", r"/api/books/inbox/(?P<vid>\d+)/reject", books_reject),
    ("POST", r"/api/books/tasks/(?P<task_id>[^/]+)/close", books_close_task),
    ("GET", r"/api/books/parties", lambda q, b, u: _books().parties(q.get("branch") or None, q.get("kind") or None)),
    ("GET", r"/api/books/accounts", lambda q, b, u: _books().accounts(q.get("branch") or None)),
    ("GET", r"/api/books/ledger", lambda q, b, u: _books().ledger(q["account"], q.get("branch") or None,
                                                                  q.get("start") or "2000-01-01", q.get("end") or "2999-12-31")),
    ("GET", r"/api/books/profit", books_profit),
    ("GET", r"/api/books/cashbook", lambda q, b, u: _books().cashbook(q["branch"], q.get("date") or None)),
    ("GET", r"/api/books/aging", lambda q, b, u: _books().aging(q["branch"])),
    ("GET", r"/api/books/stock", lambda q, b, u: _books().stock_report(q.get("branch") or None)),
    ("GET", r"/api/books/users", books_users),
    ("GET", r"/api/books/userlog", lambda q, b, u: _books().userlog(min(int(q.get("limit") or 150), 500), q.get("user") or None)),
]


def dispatch(method: str, path: str, query_json: str = "{}", body_json: str = "{}", user: str = "owner") -> str:
    """Route one request. Returns JSON text: {"status": int, "data": ...}."""
    q = json.loads(query_json or "{}")
    try:
        b = json.loads(body_json or "{}") or {}
    except ValueError:
        b = {}
    for m, pattern, fn in ROUTES:
        hit = re.fullmatch(pattern, path)
        if hit and m == method.upper():
            try:
                data = fn(q, b, user or "owner", **hit.groupdict())
                return json.dumps({"status": 200, "data": data}, ensure_ascii=False, default=str)
            except HTTPError as e:
                return json.dumps({"status": e.status, "data": {"detail": e.detail}}, default=str)
            except KeyError as e:
                return json.dumps({"status": 422, "data": {"detail": f"Missing {e}"}})
    return json.dumps({"status": 404, "data": {"detail": "Not found"}})
