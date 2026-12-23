"""HTTP API and web app.  Run:  uvicorn rahbar.server:app --port 8000"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import tools as tl
from .agent import RahbarAgent

WEB = Path(__file__).resolve().parents[1] / "web"

app = FastAPI(title="Rahbar API", version="1.0.0",
              description="Multilingual AI sales agent for tyre and auto-parts retailers.")
agent = RahbarAgent()


class ChatIn(BaseModel):
    session: str = Field(min_length=4, max_length=64)
    message: str = Field(min_length=1, max_length=1000)


@app.post("/api/chat")
def chat(body: ChatIn):
    return asdict(agent.chat(body.session, body.message))


@app.get("/api/meta")
def meta():
    return {"engine": agent.engine, "shop": tl.SHOP["name"], "tyres": len(tl._CATALOGUE),
            "brands": sorted({t["brand"] for t in tl._CATALOGUE})}


@app.get("/api/insights")
def insights():
    turns = tl.read_log("conversations.jsonl")
    handoffs = tl.read_log("handoffs.jsonl")
    tools = Counter(t for row in turns for t in row["tools"])
    return {
        "conversations": len({r["session"] for r in turns}),
        "messages": len(turns),
        "answered_by_agent": sum(1 for r in turns if not r["handoff"]),
        "languages": Counter(r["language"] for r in turns),
        "tools": tools,
        "handoffs": list(reversed(handoffs))[:20],
        "handoff_reasons": Counter(h["reason"] for h in handoffs),
    }


@app.post("/api/handoffs/{ticket}/close")
def close_handoff(ticket: str):
    rows = tl.read_log("handoffs.jsonl")
    if not any(r["id"] == ticket for r in rows):
        raise HTTPException(404, "ticket not found")
    for r in rows:
        if r["id"] == ticket:
            r["status"] = "closed"
    path = tl.LOG_DIR / "handoffs.jsonl"
    import json
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return {"ok": True}


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")
