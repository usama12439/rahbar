"""HTTP API and web app.  Run:  uvicorn rahbar.server:app --port 8000"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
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
    return {"engine": agent.engine, "erp_connector": "TijarahOS (demo database)", "businesses": bz.available()}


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


@app.get("/erp")
def erp_page():
    return FileResponse(WEB / "erp.html")


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")
