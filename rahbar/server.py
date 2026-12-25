"""HTTP API and web app.  Run:  uvicorn rahbar.server:app --port 8000"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import business as bz
from .agent import RahbarAgent
from .tools import read_log

WEB = Path(__file__).resolve().parents[1] / "web"

app = FastAPI(title="Rahbar API", version="2.0.0",
              description="AI sales agent that reads a business's ERP and answers customers in four languages.")
agent = RahbarAgent()


def _biz(slug: str):
    try:
        return bz.load(slug)
    except KeyError:
        raise HTTPException(404, f"Unknown business '{slug}'")


class ChatIn(BaseModel):
    business: str = Field(default="al-majeed-tyres", max_length=64)
    session: str = Field(min_length=4, max_length=64)
    message: str = Field(min_length=1, max_length=1000)


@app.post("/api/chat")
def chat(body: ChatIn):
    _biz(body.business)
    return asdict(agent.chat(body.business, body.session, body.message))


@app.get("/api/businesses")
def businesses():
    out = []
    for slug in bz.available():
        b = bz.load(slug)
        p = b.profile
        out.append({"slug": slug, "name": p["name"], "industry": p["industry"], "city": p["city"],
                    "currency": p["currency"], "erp": p["erp"], "share_prices": p["policies"]["share_prices"],
                    "chips": p["chips"], "greeting": p["text"]["greet_hint"], "products": len(b.products()),
                    "branches": [x["name_en"] for x in b.erp.branches()]})
    return out


@app.get("/api/meta")
def meta():
    return {"engine": agent.engine, "businesses": bz.available(),
            "connectors": {s: bz.load(s).erp.name for s in bz.available()}}


@app.get("/api/insights")
def insights(business: str = "al-majeed-tyres"):
    b = _biz(business)
    turns = read_log(business)
    demand = b.erp.demand()
    return {
        "conversations": len({r["session"] for r in turns}),
        "messages": len(turns),
        "answered_by_agent": sum(1 for r in turns if not r["handoff"]),
        "languages": Counter(r["language"] for r in turns),
        "tools": Counter(t for r in turns for t in r["tools"]),
        "tasks": b.erp.tasks(),
        "demand": demand,
        "reorder": [d for d in demand if not d["in_stock"]],
    }


@app.post("/api/tasks/{task_id}/close")
def close_task(task_id: str, business: str = "al-majeed-tyres"):
    if not _biz(business).erp.close_task(task_id):
        raise HTTPException(404, "task not found")
    return {"ok": True}


# ---------------------------------------------------------------- ERP back office
# A demo admin screen for the ERP that Rahbar reads. In a real deployment this
# sits behind the ERP's own login; the demo has no login so judges can try it.

class RateIn(BaseModel):
    sale_rate: float = Field(gt=0, lt=10_000_000)


class LineIn(BaseModel):
    product_id: str
    qty: int = Field(gt=0, lt=10_000)
    rate: float | None = Field(default=None, gt=0)


class VoucherIn(BaseModel):
    type: str
    branch_id: str
    to_branch_id: str | None = None
    note: str = ""
    lines: list[LineIn]


@app.get("/api/erp/{business}/summary")
def erp_summary(business: str):
    b = _biz(business)
    return b.erp.summary() | {"currency": b.profile["currency"], "branches": b.erp.branches(), "name": b.name()}


@app.get("/api/erp/{business}/products")
def erp_products(business: str):
    return _biz(business).erp.stock_table()


@app.patch("/api/erp/{business}/products/{product_id}")
def erp_set_rate(business: str, product_id: str, body: RateIn):
    try:
        return _biz(business).erp.set_rate(product_id, round(body.sale_rate, 2))
    except KeyError:
        raise HTTPException(404, "product not found")


@app.get("/api/erp/{business}/vouchers")
def erp_vouchers(business: str):
    return _biz(business).erp.vouchers()


@app.post("/api/erp/{business}/vouchers")
def erp_add_voucher(business: str, body: VoucherIn):
    try:
        return _biz(business).erp.add_voucher(body.type, body.branch_id, [l.model_dump() for l in body.lines],
                                              body.to_branch_id, body.note)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/erp/{business}/tasks")
def erp_tasks(business: str):
    return _biz(business).erp.tasks(100)


# ---------------------------------------------------------------- full ERP (TijarahOS, Al Majeed Traders edition)
BOOKS = "al-majeed-tyres"


def _books():
    e = _biz(BOOKS).erp
    if not getattr(e, "full", False):
        raise HTTPException(404, "The full ERP is not connected.")
    return e


def _run(fn, *a, **k):
    from .erp.tijarah import RightsError
    try:
        return fn(*a, **k)
    except RightsError as e:
        raise HTTPException(403, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except KeyError:
        raise HTTPException(404, "Not found.")


class BookLine(BaseModel):
    item_id: str
    qty: int = Field(gt=0, lt=10_000)
    rate: float | None = Field(default=None, ge=0)


class BookVoucher(BaseModel):
    vtype: str
    branch_id: str
    lines: list[BookLine] = []
    party_id: int | None = None
    to_branch_id: str | None = None
    account_id: str | None = None
    paid: float = 0
    amount: float = 0
    head: str = ""
    note: str = Field(default="", max_length=300)
    date: str | None = None


class Decision(BaseModel):
    paid: float | None = None
    account_id: str | None = None
    party_id: int | None = None
    reason: str = Field(default="", max_length=120)


@app.get("/api/books/meta")
def books_meta(x_user: str = Header("owner")):
    e = _books()
    from .erp.tijarah import VTYPES
    from .erp.tijarah_seed import EXPENSE_HEADS
    return {"name": "Al Majeed Traders", "erp": e.name, "user": _run(e.user, x_user), "branches": e.branches(),
            "accounts": e.accounts(), "parties": e.parties(), "companies": e.companies(), "vtypes": VTYPES,
            "expense_heads": [h[0] for h in EXPENSE_HEADS] + ["General"], "currency": "PKR"}


@app.get("/api/books/dashboard")
def books_dashboard(branch: str | None = None):
    return _books().dashboard(branch or None)


@app.get("/api/books/items")
def books_items(branch: str | None = None, x_user: str = Header("owner")):
    e = _books()
    rows = e.items(branch or None)
    if "costs" not in _run(e.user, x_user)["rights"]:
        for r in rows:
            r.pop("avg_cost", None); r.pop("value", None); r.pop("last_purchase", None)
    return rows


@app.patch("/api/books/items/{item_id}")
def books_set_rate(item_id: str, body: RateIn, x_user: str = Header("owner")):
    return _run(_books().set_rate, item_id, round(body.sale_rate, 2), x_user)


@app.get("/api/books/vouchers")
def books_vouchers(branch: str | None = None, vtype: str | None = None, status: str | None = None,
                   source: str | None = None, limit: int = 60):
    return _books().vouchers(min(limit, 300), branch or None, vtype or None, status or None, source or None)


@app.get("/api/books/vouchers/{vid}")
def books_voucher(vid: int):
    return _run(_books().voucher, vid)


@app.post("/api/books/vouchers")
def books_post(body: BookVoucher, x_user: str = Header("owner")):
    e = _books()
    return _run(e.create_voucher, x_user, body.vtype, body.branch_id, [l.model_dump() for l in body.lines],
                party_id=body.party_id, to_branch_id=body.to_branch_id, account_id=body.account_id, paid=body.paid,
                amount=body.amount, head=body.head, note=body.note, vdate=body.date)


@app.get("/api/books/inbox")
def books_inbox():
    e = _books()
    return {"requests": e.vouchers(100, status="requested", source="rahbar"),
            "handled": e.vouchers(20, source="rahbar", status="approved") + e.vouchers(10, source="rahbar", status="rejected"),
            "tasks": e.tasks(60), "demand": e.demand(), "summary": e.ai_summary(),
            "conversations": read_log(BOOKS)[-40:][::-1]}


@app.post("/api/books/inbox/{vid}/approve")
def books_approve(vid: int, body: Decision, x_user: str = Header("owner")):
    return _run(_books().approve, vid, x_user, body.paid, body.account_id, body.party_id)


@app.post("/api/books/inbox/{vid}/reject")
def books_reject(vid: int, body: Decision, x_user: str = Header("owner")):
    return _run(_books().reject, vid, x_user, body.reason)


@app.post("/api/books/tasks/{task_id}/close")
def books_close_task(task_id: str):
    if not _books().close_task(task_id):
        raise HTTPException(404, "task not found")
    return {"ok": True}


@app.get("/api/books/parties")
def books_parties(branch: str | None = None, kind: str | None = None):
    return _books().parties(branch or None, kind or None)


@app.get("/api/books/accounts")
def books_accounts(branch: str | None = None):
    return _books().accounts(branch or None)


@app.get("/api/books/ledger")
def books_ledger(account: str, branch: str | None = None, start: str = "2000-01-01", end: str = "2999-12-31"):
    return _books().ledger(account, branch or None, start, end)


@app.get("/api/books/profit")
def books_profit(start: str, end: str, branch: str | None = None):
    e = _books()
    out = {"group": e.profit(None, start, end)}
    out["branches"] = [{"branch_id": b["id"], "branch": b["name_en"], **e.profit(b["id"], start, end)} for b in e.branches()]
    return out


@app.get("/api/books/cashbook")
def books_cashbook(branch: str, date: str | None = None):
    return _books().cashbook(branch, date)


@app.get("/api/books/aging")
def books_aging(branch: str):
    return _books().aging(branch)


@app.get("/api/books/stock")
def books_stock(branch: str | None = None):
    return _books().stock_report(branch or None)


@app.get("/api/books/users")
def books_users():
    from .erp.tijarah import AGENT_DENIED
    return {"users": _books().users(), "agent_denied": AGENT_DENIED}


@app.get("/api/books/userlog")
def books_userlog(user: str | None = None, limit: int = 150):
    return _books().userlog(min(limit, 500), user or None)


# Smart actions and "Ask your books" share one implementation with the in-browser demo (webapi.py).
@app.api_route("/api/books/smart{rest:path}", methods=["GET", "POST"])
@app.api_route("/api/books/ask{rest:path}", methods=["GET", "POST"])
async def books_shared(request: Request, x_user: str = Header("owner")):
    import json as _json
    from . import webapi
    body = (await request.body()).decode() if request.method == "POST" else "{}"
    out = _json.loads(webapi.dispatch(request.method, request.url.path, _json.dumps(dict(request.query_params)),
                                      body or "{}", x_user))
    if out["status"] != 200:
        raise HTTPException(out["status"], out["data"].get("detail"))
    return out["data"]


@app.get("/erp")
def erp_page():
    return FileResponse(WEB / "erp" / "index.html")


@app.get("/erp-lite")
def erp_lite_page():
    return FileResponse(WEB / "erp.html")


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")
app.mount("/erp-assets", StaticFiles(directory=WEB / "erp"), name="erp-assets")
