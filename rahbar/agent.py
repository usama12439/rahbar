"""Rahbar agent: plans which tools to call, calls them, and writes the reply.

Two engines share the same tools and guardrails:
  * "gemini"  - Google Gemini with function calling (set GEMINI_API_KEY).
  * "offline" - a deterministic planner, so the agent runs with no API key
                and every demo step is reproducible.
If the model fails or breaks a rule, the agent falls back to the offline planner.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from . import guardrails as g
from . import tools as tl
from .lang import detect_language
from .responses import LABELS, branch_name, ltr, say, tyre_line

COMPARE_WORDS = re.compile(r"\b(compare|comparison|vs|versus|difference|better|farq|muqabla|behtar)\b|موازنہ|فرق|بہتر|قارن|مقارنة|الفرق|أفضل", re.I)
STOCK_WORDS = re.compile(r"\b(stock|available|availability|branch|have it|dastiyab|maujood)\b|دستیاب|موجود|اسٹاک|برانچ|متوفر|المخزون|فرع", re.I)
HOURS_WORDS = re.compile(r"\b(open|hours|timing|timings|location|address|where|close|closing)\b|اوقات|کھلی|کہاں|ساعات|مفتوح|العنوان|أين", re.I)
GREET_WORDS = re.compile(r"^\s*(hi|hello|hey|salam|assalam[a-z ]*|aoa|salaam)\b|^\s*(السلام|سلام|مرحبا|أهلا|اهلا)", re.I)
CHEAP_WORDS = re.compile(r"\b(budget|cheap|economical|value|sasta|saste|kifayati)\b|سستا|سستے|کفایتی|اقتصادي|رخيص", re.I)
PREMIUM_WORDS = re.compile(r"\b(premium|best|top|branded)\b|بہترین|پریمیم|ممتاز|الأفضل|فاخر", re.I)
CHINA_WORDS = re.compile(r"\b(chinese|china|chaina|cheeni)\b|چائنہ|چینی|صيني|صينية|الصين", re.I)
USE_WORDS = {
    "highway": re.compile(r"\b(highway|motorway|long trips?|travel)\b|موٹروے|ہائی وے|سفر|الطريق السريع|سفر", re.I),
    "all-terrain": re.compile(r"\b(off ?road|desert|all.?terrain|sand)\b|کچا|صحرا|الصحراء|رمل", re.I),
    "economy": re.compile(r"\b(fuel|mileage|average|petrol)\b|پٹرول|ایوریج|وقود", re.I),
    "comfort": re.compile(r"\b(comfort|quiet|smooth|soft)\b|آرام|خاموش|هادئ|مريح", re.I),
}

BRANDS = sorted({t["brand"] for t in tl._CATALOGUE})
TYRE_WORDS = re.compile(r"\b(tyre|tyres|tire|tires|wheel|rim|car|gari|gaari|size|puncture|alignment)\b|ٹائر|گاڑی|ٹائروں|إطار|إطارات|سيارة|مقاس", re.I)

SYSTEM_PROMPT = """You are Rahbar, the customer assistant for {shop}, a tyre retailer with three branches.
Rules you must always follow:
- Reply in the customer's language: English, Urdu script, Roman Urdu or Arabic (detected: {lang}).
- Only state facts returned by your tools. Never invent a tyre, a size or a stock number.
- Never give, estimate or hint at a price, and never take a booking or hold stock. For either, call handoff_to_staff and tell the customer staff will confirm.
- Fitment sizes vary by year and trim, so always ask the customer to confirm the size on their current tyre.
- If you are unsure, or the request is outside tyres, call handoff_to_staff rather than guessing.
- Do not ask for or repeat phone numbers, ID numbers or number plates.
- Keep replies short: at most 4 tyres, one line each, then one follow-up question."""


@dataclass
class Session:
    size: str | None = None
    vehicle: str | None = None
    last_ids: list[str] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)


@dataclass
class Reply:
    text: str
    language: str
    engine: str
    tools: list[dict] = field(default_factory=list)
    cards: list[dict] = field(default_factory=list)
    handoff: str | None = None


class RahbarAgent:
    def __init__(self, engine: str | None = None):
        self.engine = engine or ("gemini" if os.getenv("GEMINI_API_KEY") else "offline")
        self.sessions: dict[str, Session] = {}
        self._client = None

    # ------------------------------------------------------------ public
    def chat(self, session_id: str, message: str) -> Reply:
        s = self.sessions.setdefault(session_id, Session())
        lang = detect_language(message)
        reply = None
        if self.engine == "gemini":
            try:
                reply = self._gemini(s, message, lang)
                if not g.reply_is_safe(reply.text):
                    reply = None  # model quoted a price: fall back to the rule-based answer
            except Exception:  # network, quota or schema errors
                reply = None
        if reply is None:
            reply = self._offline(s, message, lang)
        s.history += [{"role": "user", "text": message}, {"role": "agent", "text": reply.text}]
        tl.log_turn(session_id, lang, message, reply.text, [t["name"] for t in reply.tools], bool(reply.handoff))
        return reply

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _call(trace: list, name: str, **args):
        result = tl.TOOLS[name](**args)
        trace.append({"name": name, "args": args})
        return result

    def _handoff(self, trace, reason, message, lang):
        return self._call(trace, "handoff_to_staff", reason=reason, summary=message, language=lang)["ticket"]

    # ------------------------------------------------------------ offline planner
    def _offline(self, s: Session, msg: str, lang: str) -> Reply:
        trace: list[dict] = []

        if g.out_of_scope(msg):
            return Reply(say("out_of_scope", lang), lang, "offline", trace)
        if g.asks_price(msg):
            t = self._handoff(trace, "price request", msg, lang)
            return Reply(say("price_policy", lang, ticket=t), lang, "offline", trace, handoff=t)
        if g.asks_booking(msg):
            t = self._handoff(trace, "booking request", msg, lang)
            return Reply(say("booking_policy", lang, ticket=t), lang, "offline", trace, handoff=t)
        if HOURS_WORDS.search(msg) and not STOCK_WORDS.search(msg):
            info = self._call(trace, "shop_info")
            branches = LABELS["sep"][lang].join(branch_name(b, lang) for b in info["branches"])
            return Reply(say("shop_info", lang, branches=branches), lang, "offline", trace)

        # Understand the car or size in this message.
        prefix = ""
        size = tl.normalise_size(msg)
        if not size:
            v = (self._call(trace, "find_vehicle_size", vehicle=re.sub(r"city branch|سٹی برانچ|فرع المدينة", "", msg, flags=re.I))
                 if self._mentions_vehicle(msg) else None)
            if v and v["found"]:
                s.vehicle = v["vehicle"]
                size = v["sizes"][0]
                sizes = LABELS["or"][lang].join(ltr(x, lang) for x in v["sizes"])
                prefix = say("vehicle_sizes", lang, vehicle=v["vehicle"], sizes=sizes) + "\n\n"
        if size:
            if size != s.size:
                s.last_ids = []
            s.size = size

        if COMPARE_WORDS.search(msg) and (s.last_ids or s.size):
            return self._compare(s, msg, lang, trace)
        if STOCK_WORDS.search(msg) and (s.last_ids or s.size):
            return self._stock(s, msg, lang, trace)

        if s.size:
            return self._search(s, msg, lang, trace, prefix)

        if GREET_WORDS.search(msg):
            return Reply(say("greeting", lang), lang, "offline", trace)
        if len(msg.split()) <= 3 and not tl.normalise_size(msg):
            return Reply(say("ask_size", lang), lang, "offline", trace)
        if not TYRE_WORDS.search(msg):
            return Reply(say("out_of_scope", lang), lang, "offline", trace)
        t = self._handoff(trace, "agent unsure", msg, lang)
        return Reply(say("unsure", lang, ticket=t), lang, "offline", trace, handoff=t)

    @staticmethod
    def _mentions_vehicle(msg: str) -> bool:
        cleaned = re.sub(r"city branch|سٹی برانچ|فرع المدينة", "", msg, flags=re.I)
        return tl.find_vehicle_size(cleaned)["found"]

    def _filters(self, msg: str) -> dict:
        f = {}
        if CHEAP_WORDS.search(msg):
            f["tier"] = "value"
        elif PREMIUM_WORDS.search(msg):
            f["tier"] = "premium"
        if CHINA_WORDS.search(msg):
            f["origin"] = "China"
        for use, rx in USE_WORDS.items():
            if rx.search(msg):
                f["use"] = use
                break
        return f

    def _search(self, s, msg, lang, trace, prefix=""):
        res = self._call(trace, "search_tyres", size=s.size, **self._filters(msg))
        if not res["tyres"]:
            t = self._handoff(trace, "size not stocked", f"Customer needs {s.size}", lang)
            return Reply(prefix + say("no_results", lang, size=s.size, ticket=t), lang, "offline", trace, handoff=t)
        s.last_ids = [t["id"] for t in res["tyres"]]
        lines = "\n".join(f"• {tyre_line(t, lang)}" for t in res["tyres"])
        text = f'{prefix}{say("results_intro", lang, size=res["size"])}\n{lines}\n\n{say("results_outro", lang)}'
        return Reply(text, lang, "offline", trace, cards=res["tyres"])

    def _pick_ids(self, s, msg) -> list[str]:
        """Tyres the customer named (by brand or model), else the top results shown."""
        named = []
        low = msg.lower()
        for i in s.last_ids:
            t = tl.get_tyre(i)
            if t["brand"].lower() in low or t["model"].lower() in low:
                named.append(i)
        if not named and s.size:
            for t in tl.search_tyres(s.size, in_stock_only=False, limit=50)["tyres"]:
                if t["brand"].lower() in low or t["model"].lower() in low:
                    named.append(t["id"])
        return named or s.last_ids

    def _compare(self, s, msg, lang, trace):
        if not s.last_ids:
            self._search(s, msg, lang, trace)
        ids = self._pick_ids(s, msg)[:2]
        if len(ids) < 2:
            ids = s.last_ids[:2]
        res = self._call(trace, "compare_tyres", tyre_ids=ids)
        if "error" in res:
            return Reply(say("ask_size", lang), lang, "offline", trace)
        t1, t2 = res["tyres"][:2]
        n = lambda t: f'{t["brand"]} {t["model"]}'
        grip = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1}
        points, score = [], {t1["id"]: 0, t2["id"]: 0}
        for key, better in (("v_life", lambda t: t["treadwear"]), ("v_grip", lambda t: grip[t["wet_grip"]]),
                            ("v_quiet", lambda t: -t["noise_db"]), ("v_warranty", lambda t: t["warranty_km"])):
            if better(t1) != better(t2):
                win = t1 if better(t1) > better(t2) else t2
                score[win["id"]] += 1
                points.append(say(key, lang, a=n(win)))
        sep = LABELS["sep"][lang]
        body = sep.join(points)
        end = "۔" if lang == "ur" else "."
        verdict = (body[:1].upper() + body[1:] + end + " ") if body else ""
        if score[t1["id"]] != score[t2["id"]]:
            best = t1 if score[t1["id"]] > score[t2["id"]] else t2
            verdict += say("v_overall", lang, a=n(best))
        else:
            verdict += say("v_even", lang)
        lines = "\n".join(f"• {tyre_line(t, lang)}" for t in res["tyres"])
        text = f'{say("compare_intro", lang)}\n{lines}\n\n{verdict}'
        return Reply(text, lang, "offline", trace, cards=res["tyres"])

    def _stock(self, s, msg, lang, trace):
        if not s.last_ids:
            self._search(s, msg, lang, trace)
        brand = next((b for b in BRANDS if b.lower() in msg.lower()), None)
        if brand and not any(tl.get_tyre(i)["brand"] == brand for i in self._pick_ids(s, msg)):
            top = tl.get_tyre(s.last_ids[0])
            alt = f'{top["brand"]} {top["model"]}'
            return Reply(say("brand_missing", lang, brand=brand, size=s.size, alt=alt), lang, "offline", trace)
        tid = self._pick_ids(s, msg)[0]
        res = self._call(trace, "check_stock", tyre_id=tid)
        lines = LABELS["sep"][lang].join(f"{branch_name(b, lang)} {ltr(n, lang)}" for b, n in res["branches"].items())
        return Reply(say("stock", lang, name=res["name"], lines=lines, total=res["total"]), lang, "offline", trace)

    # ------------------------------------------------------------ Gemini engine
    def _gemini(self, s: Session, msg: str, lang: str) -> Reply:
        from google import genai
        from google.genai import types

        if self._client is None:
            self._client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        fns = [f for n, f in tl.TOOLS.items()]
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT.format(shop=tl.SHOP["name"], lang=lang),
            tools=fns,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.2,
        )
        contents = []
        for h in s.history[-8:]:
            contents.append(types.Content(role="user" if h["role"] == "user" else "model",
                                          parts=[types.Part(text=h["text"])]))
        contents.append(types.Content(role="user", parts=[types.Part(text=msg)]))

        trace, cards, handoff = [], [], None
        for _ in range(5):  # at most 5 rounds of tool calls
            resp = self._client.models.generate_content(model=model, contents=contents, config=config)
            calls = resp.function_calls or []
            if not calls:
                return Reply(resp.text or "", lang, "gemini", trace, cards, handoff)
            contents.append(resp.candidates[0].content)
            parts = []
            for c in calls:
                args = dict(c.args or {})
                result = tl.TOOLS[c.name](**args) if c.name in tl.TOOLS else {"error": "unknown tool"}
                trace.append({"name": c.name, "args": args})
                if c.name == "search_tyres":
                    cards = result.get("tyres", [])
                    s.last_ids = [t["id"] for t in cards]
                if c.name == "handoff_to_staff":
                    handoff = result.get("ticket")
                parts.append(types.Part.from_function_response(name=c.name, response={"result": result}))
            contents.append(types.Content(role="user", parts=parts))
        raise RuntimeError("too many tool rounds")
