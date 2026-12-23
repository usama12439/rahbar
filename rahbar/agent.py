"""Rahbar agent: plans which tools to call, calls them, and writes the reply.

Two engines share the same tools, the same ERP data and the same guardrails:
  * "gemini"  - Google Gemini with function calling (set GEMINI_API_KEY).
  * "offline" - a deterministic planner, so Rahbar runs with no API key and
                every demo step is reproducible.
If the model fails or breaks a rule, the agent falls back to the offline planner.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from . import guardrails as g
from .business import Business, load
from .lang import detect_language
from .responses import LABELS, ltr, money, product_line, say
from .tools import Toolkit, log_turn

COMPARE_WORDS = re.compile(r"\b(compare|comparison|vs|versus|difference|better|farq|muqabla|behtar)\b|موازنہ|فرق|بہتر|قارن|مقارنة|الفرق|أفضل", re.I)
STOCK_WORDS = re.compile(r"\b(stock|available|availability|branch|have it|dastiyab|maujood)\b|دستیاب|موجود|اسٹاک|برانچ|متوفر|المخزون|فرع", re.I)
HOURS_WORDS = re.compile(r"\b(open|hours|timing|timings|location|address|close|closing)\b|اوقات|کھلی|ساعات|مفتوح|العنوان", re.I)
GREET_WORDS = re.compile(r"^\s*(hi|hello|hey|salam|assalam[a-z ]*|aoa|salaam)\b|^\s*(السلام|سلام|مرحبا|أهلا|اهلا)", re.I)
CHEAP_WORDS = re.compile(r"\b(budget|cheap|cheapest|economical|value|sasta|saste|kifayati)\b|سستا|سستے|کفایتی|اقتصادي|رخيص", re.I)
PREMIUM_WORDS = re.compile(r"\b(premium|best|top|branded|fast)\b|بہترین|پریمیم|ممتاز|الأفضل|فاخر|سريع", re.I)
ORDER_WORDS = re.compile(
    r"\b(i'?ll take|i will take|i want to buy|i'?d like to buy|order|place an order|lena hai|le lunga|chahiye order|kharidna|khareedna|book karo|order karo|bhej do)\b"
    r"|خریدنا|آرڈر|لینا ہے|لے لوں|أريد شراء|اشتري|أشتري|اطلب|أطلب|طلب",
    re.I)
QTY = re.compile(r"(?<![\d/])(\d{1,2})(?![\d/])\s*(?:x|pcs|pieces|tyres|tires|ٹائر|عدد|قطع|of)?", re.I)
QTY_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "pair": 2, "set": 4, "ek": 1, "do": 2,
             "teen": 3, "chaar": 4, "char": 4, "ایک": 1, "دو": 2, "تین": 3, "چار": 4, "واحد": 1, "اثنين": 2, "أربعة": 4, "اربعة": 4}
DISCOUNT_WORDS = re.compile(r"\b(discount|kam kar|kam karo|last price|best price|final price kam|rebate|concession)\b|رعایت|ڈسکاؤنٹ|کم کر|خصم|تخفيض", re.I)
INTERNAL_WORDS = re.compile(r"\b(cost price|purchase price|buying price|purchase rate|cost rate|margin|profit|wholesale|dealer price|khareed ki)\b"
                            r"|قیمت خرید|خرید کی|منافع|سعر الشراء|سعر التكلفة|هامش|ربح|أرباح", re.I)
WHERE_WORDS = re.compile(r"\b(where|kahan|kidhar|location|address|directions?)\b|کہاں|کدھر|پتہ|أين|وين|عنوان|موقع", re.I)
CONTACT_WORDS = re.compile(r"\b(call me|call back|callback|contact me|whatsapp me|my number|mera number|mujhe call|call karo|call kar)\b"
                           r"|مجھے کال|میرا نمبر|کال کریں|اتصل بي|رقمي|كلمني", re.I)
CONTACT_PHONE = re.compile(r"(?:\+|\b0)\d[\d\s\-]{8,}\d")
CHINA_WORDS = re.compile(r"\b(chinese|china|chaina|cheeni)\b|چائنہ|چینی|صيني|صينية|الصين", re.I)
USE_WORDS = {
    "highway": re.compile(r"\b(highway|motorway|long trips?)\b|موٹروے|الطريق السريع", re.I),
    "all-terrain": re.compile(r"\b(off ?road|desert|all.?terrain|sand)\b|کچا|صحرا|الصحراء|رمل", re.I),
    "economy": re.compile(r"\b(fuel|mileage|average|petrol)\b|پٹرول|ایوریج|وقود", re.I),
    "comfort": re.compile(r"\b(comfort|quiet|smooth|soft)\b|آرام|خاموش|هادئ|مريح", re.I),
}

SYSTEM_PROMPT = """You are Rahbar, the sales assistant for {shop} ({industry}, {city}). You are connected to the
shop's ERP ({erp}); your tools read live products, stock per branch and, where allowed, prices.
Rules you must always follow:
- Reply in the customer's language: English, Urdu script, Roman Urdu or Arabic (detected: {lang}).
- Only state facts your tools returned. Never invent a product, a spec, a stock figure or a price.
- Prices: {price_rule}
- Never take a booking or hold stock. If the customer wants to buy, use place_order: it sends a sale order
  to the ERP for staff to confirm; nothing is charged and no stock moves until they post the invoice.
  If the customer's branch has none but another branch does, use request_transfer (staff approve it).
- You are a user of the ERP with limited rights: you cannot change rates, see cost prices or read ledgers.
- Use find_fit when the customer names a vehicle or device. {fit_rule}
- If you are unsure or the request is outside the shop's products, call handoff_to_staff instead of guessing.
- Do not ask for or repeat phone numbers, ID numbers or number plates.
- Keep replies short: at most 4 products, one line each, then one follow-up question."""


@dataclass
class Session:
    keys: list[str] = field(default_factory=list)
    thing: str | None = None
    category: str | None = None
    last_ids: list[str] = field(default_factory=list)
    branch: str | None = None
    focus: str | None = None
    history: list[dict] = field(default_factory=list)


@dataclass
class Reply:
    text: str
    language: str
    engine: str
    business: str
    tools: list[dict] = field(default_factory=list)
    cards: list[dict] = field(default_factory=list)
    handoff: str | None = None


class RahbarAgent:
    def __init__(self, engine: str | None = None):
        self.engine = engine or ("gemini" if os.getenv("GEMINI_API_KEY") else "offline")
        self.sessions: dict[tuple, Session] = {}
        self._client = None

    # ------------------------------------------------------------ public
    def chat(self, business: str, session_id: str, message: str) -> Reply:
        biz = load(business)
        s = self.sessions.setdefault((business, session_id), Session())
        lang = detect_language(message)
        kit = Toolkit(biz, session_id, lang)
        reply = None
        if self.engine == "gemini":
            try:
                reply, allowed = self._gemini(biz, kit, s, message, lang)
                if not g.reply_is_safe(reply.text, allowed):
                    reply = None  # the model mentioned a price the ERP didn't give it
            except Exception:  # network, quota or schema errors
                reply = None
        if reply is None:
            reply = self._offline(biz, kit, s, message, lang)
        s.history += [{"role": "user", "text": message}, {"role": "agent", "text": reply.text}]
        log_turn(business, session_id, lang, message, reply.text, [t["name"] for t in reply.tools], bool(reply.handoff))
        return reply

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _call(kit: Toolkit, trace: list, name: str, **args):
        result = kit.as_functions()[name](**args)
        trace.append({"name": name, "args": args})
        return result

    def _reply(self, biz, text, lang, trace, cards=None, handoff=None):
        return Reply(text, lang, "offline", biz.slug, trace, cards or [], handoff)

    def _handoff(self, kit, trace, reason, message):
        return self._call(kit, trace, "handoff_to_staff", reason=reason, summary=message)["task"]

    @staticmethod
    def _filters(msg: str) -> dict:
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

    @staticmethod
    def _branch_in(biz: Business, msg: str) -> str | None:
        low = msg.lower()
        found = []
        for bid, b in biz.branch_names().items():
            names = [b["name_en"].lower(), b["name_ur"], b["name_ar"]]
            short = re.sub(r"\s+(tyres|branch)$", "", b["name_en"].lower())
            if short != b["name_en"].lower() and not short.startswith("al majeed"):
                names.append(short)
            if b.get("is_head"):
                names += ["head office", "warehouse", "godown", "ہیڈ آفس", "گودام", "المستودع", "المكتب الرئيسي"]
            hit = max((len(n) for n in names if n and n in low), default=0)
            if hit:
                found.append((hit, bid))
        return max(found)[1] if found else None

    def _what(self, biz, s, lang) -> str:
        cat = biz.profile["categories"].get(s.category, {}).get("label", {}).get(lang) if s.category else None
        if s.thing and cat:
            return LABELS["for"][lang].format(cat=cat, thing=ltr(s.thing, lang))
        if biz.key_regex and s.keys:
            return ltr(s.keys[0], lang)
        return ltr(s.thing, lang) if s.thing else (cat or biz.name(lang))

    # ------------------------------------------------------------ offline planner
    def _offline(self, biz: Business, kit: Toolkit, s: Session, msg: str, lang: str) -> Reply:
        trace: list[dict] = []
        shop = biz.name(lang)

        if CONTACT_PHONE.search(msg) or g.EMAIL.search(msg) or CONTACT_WORDS.search(msg):
            return self._reply(biz, say("privacy_contact", lang, hours=biz.profile["hours"][lang]), lang, trace)
        if g.out_of_scope(msg):
            return self._reply(biz, say("out_of_scope", lang, shop=shop), lang, trace)
        if INTERNAL_WORDS.search(msg):
            return self._reply(biz, say("internal_refused", lang), lang, trace)
        shares = biz.policies["share_prices"]
        if shares and DISCOUNT_WORDS.search(msg):
            t = self._handoff(kit, trace, "discount request", msg)
            return self._reply(biz, say("discount_policy", lang, ticket=t), lang, trace, handoff=t)
        price_asked = g.asks_price(msg)
        if price_asked:
            new_item = biz.find_key(msg) or kit.find_fit(msg)["found"] or biz.find_category(msg)
            if shares and s.last_ids and not new_item:
                ids = self._pick_ids(biz, s, msg)[:3]
                res = self._call(kit, trace, "get_prices", product_ids=ids)
                lines = "\n".join(f'• {ltr(p["name"], lang)}: {money(p["price"], p["currency"], lang)}' for p in res["prices"])
                return self._reply(biz, say("price_list", lang, lines=lines).replace("\u2066\u2066", "\u2066"), lang, trace)
            if not shares:
                t = self._handoff(kit, trace, "price request", msg)
                return self._reply(biz, say("price_policy", lang, ticket=t), lang, trace, handoff=t)
            if not new_item:
                return self._reply(biz, say("price_which", lang), lang, trace)
            # A price question that names a size or car: search it, the results carry today's rates.
        if ORDER_WORDS.search(msg) and not price_asked and (s.last_ids or s.keys):
            return self._order(biz, kit, s, msg, lang, trace)
        branch_q = self._branch_in(biz, msg)
        if branch_q and WHERE_WORDS.search(msg) and not biz.find_key(msg):
            self._call(kit, trace, "business_info")
            return self._reply(biz, say("branch_info", lang, branch=biz.branch_label(branch_q, lang),
                                        city=biz.profile.get("city_l", {}).get(lang, biz.profile["city"]),
                                        hours=biz.profile["hours"][lang]), lang, trace)
        if g.asks_booking(msg):
            t = self._handoff(kit, trace, "booking request", msg)
            return self._reply(biz, say("booking_policy", lang, ticket=t), lang, trace, handoff=t)
        if HOURS_WORDS.search(msg) and not STOCK_WORDS.search(msg):
            self._call(kit, trace, "business_info")
            branches = LABELS["sep"][lang].join(biz.branch_label(b, lang) for b in biz.branch_names())
            return self._reply(biz, say("shop_info", lang, shop=shop, hours=biz.profile["hours"][lang], branches=branches), lang, trace)

        # Work out what the customer needs from this message.
        prefix = ""
        cleaned = msg
        for b in biz.branch_names().values():
            cleaned = re.sub(re.escape(b["name_en"]), "", cleaned, flags=re.I).replace(b["name_ur"], "").replace(b["name_ar"], "")
        key = biz.find_key(cleaned)
        category = biz.find_category(cleaned)
        if key:
            if [key] != s.keys:
                s.last_ids = []
            s.keys, s.thing = [key], None
        else:
            fit = kit.find_fit(cleaned)
            if fit["found"]:
                self._call(kit, trace, "find_fit", item=fit["name"])
                if fit["keys"] != s.keys:
                    s.last_ids = []
                s.keys, s.thing = fit["keys"], fit["name"]
                keys_txt = LABELS["or"][lang].join(ltr(k, lang) for k in fit["keys"])
                prefix = biz.text("fitment", lang).format(thing=ltr(fit["name"], lang), keys=keys_txt) + "\n\n"
        if category:
            if category != s.category:
                s.last_ids = []
            s.category = category

        branch = self._branch_in(biz, msg)
        if branch and (s.last_ids or s.keys or s.category):
            return self._at_branch(biz, kit, s, msg, lang, trace, branch)
        if COMPARE_WORDS.search(msg) and (s.last_ids or s.keys or s.category):
            return self._compare(biz, kit, s, msg, lang, trace)
        if STOCK_WORDS.search(msg) and (s.last_ids or s.keys or s.category):
            return self._stock(biz, kit, s, msg, lang, trace)
        if s.keys or s.category:
            return self._search(biz, kit, s, msg, lang, trace, prefix)

        if GREET_WORDS.search(msg):
            return self._reply(biz, say("greeting", lang, shop=shop, hint=biz.text("greet_hint", lang)).replace("\u2066", "").replace("\u2069", ""), lang, trace)
        if len(msg.split()) <= 4 or branch:
            return self._reply(biz, biz.text("ask", lang), lang, trace)
        if not re.search(r"\b(tyre|tire|phone|case|charger|size|stock|product)\b|ٹائر|فون|گاڑی|إطار|جوال|سيارة|مقاس", msg, re.I):
            return self._reply(biz, say("out_of_scope", lang, shop=shop), lang, trace)
        t = self._handoff(kit, trace, "agent unsure", msg)
        return self._reply(biz, say("unsure", lang, ticket=t), lang, trace, handoff=t)

    @staticmethod
    def _key(biz, s) -> str:
        # Tyre sizes: search the first size and ask the customer to confirm it. Devices: use every compatible key.
        return " ".join(s.keys[:1] if biz.key_regex else s.keys)

    def _search(self, biz, kit, s, msg, lang, trace, prefix=""):
        res = self._call(kit, trace, "search_products", key=self._key(biz, s), category=s.category or "", **self._filters(msg))
        what = self._what(biz, s, lang)
        if not res["in_stock"]:
            t = self._handoff(kit, trace, "not in stock", f"Customer asked for {' '.join(s.keys)} {s.category or ''}".strip())
            return self._reply(biz, prefix + say("none_in_stock", lang, what=what, ticket=t).replace("\u2066\u2066", "\u2066").replace("\u2069\u2069", "\u2069"), lang, trace, handoff=t)
        s.last_ids = [p["id"] for p in res["products"]]
        s.focus = None
        lines = "\n".join(f"• {product_line(p, biz.profile['metrics'], lang)}" for p in res["products"])
        intro = say("results_intro", lang, what=what).replace("\u2066\u2066", "\u2066").replace("\u2069\u2069", "\u2069")
        return self._reply(biz, f'{prefix}{intro}\n{lines}\n\n{say("results_outro", lang)}', lang, trace, res["products"])

    def _pick_ids(self, biz, s, msg) -> list[str]:
        """Products the customer named (by brand or model), else the ones just shown."""
        low = msg.lower()
        pool = s.last_ids or []
        products = {p["id"]: p for p in biz.products()}
        by_model = [i for i in pool if products[i]["model"].lower() in low]
        by_brand = [i for i in pool if products[i]["brand"].lower() in low]
        if by_model or by_brand:
            return by_model or by_brand
        if s.focus in pool:
            return [s.focus] + [i for i in pool if i != s.focus]
        return pool

    def _named(self, biz, s, msg) -> bool:
        low = msg.lower()
        return any(p["model"].lower() in low or p["brand"].lower() in low
                   for p in biz.products() if p["id"] in (s.last_ids or []))

    def _ensure_results(self, biz, kit, s, msg, lang, trace):
        if not s.last_ids:
            res = self._call(kit, trace, "search_products", key=self._key(biz, s), category=s.category or "", **self._filters(msg))
            s.last_ids = [p["id"] for p in res["products"]]

    def _compare(self, biz, kit, s, msg, lang, trace):
        self._ensure_results(biz, kit, s, msg, lang, trace)
        ids = self._pick_ids(biz, s, msg)[:2]
        if len(ids) < 2:
            ids = s.last_ids[:2]
        res = self._call(kit, trace, "compare_products", product_ids=ids)
        if "error" in res:
            return self._reply(biz, biz.text("ask", lang), lang, trace)
        p1, p2 = res["products"][:2]
        name = {p["id"]: f'{p["brand"]} {p["model"]}' for p in res["products"]}
        points, score = [], {p1["id"]: 0, p2["id"]: 0}
        for key, winner in res["winners"].items():
            if winner in score:
                score[winner] += 1
                points.append(biz.profile["verdicts"][key][lang].format(a=ltr(name[winner], lang)))
        body = LABELS["sep"][lang].join(points)
        verdict = (body[:1].upper() + body[1:] + ("۔" if lang == "ur" else ".") + " ") if body else ""
        if score[p1["id"]] != score[p2["id"]]:
            best = p1 if score[p1["id"]] > score[p2["id"]] else p2
            verdict += say("v_overall", lang, a=name[best["id"]])
        else:
            verdict += say("v_even", lang)
        lines = "\n".join(f"• {product_line(p, biz.profile['metrics'], lang)}" for p in res["products"])
        return self._reply(biz, f'{say("compare_intro", lang)}\n{lines}\n\n{verdict}', lang, trace, res["products"])

    def _named_brand_missing(self, biz, s, msg, lang):
        brands = {p["brand"] for p in biz.products()}
        brand = next((b for b in brands if b.lower() in msg.lower()), None)
        if brand and s.last_ids:
            shown = {p["id"]: p for p in biz.products() if p["id"] in s.last_ids}
            if not any(p["brand"] == brand for p in shown.values()):
                top = shown[s.last_ids[0]]
                return say("brand_missing", lang, brand=brand, what=self._what(biz, s, lang), alt=f'{top["brand"]} {top["model"]}')
        return None

    def _stock(self, biz, kit, s, msg, lang, trace):
        self._ensure_results(biz, kit, s, msg, lang, trace)
        missing = self._named_brand_missing(biz, s, msg, lang)
        if missing:
            return self._reply(biz, missing, lang, trace)
        s.focus = self._pick_ids(biz, s, msg)[0]
        res = self._call(kit, trace, "check_stock", product_id=s.focus)
        lines = LABELS["sep"][lang].join(f"{biz.branch_label(b, lang)} {ltr(res['branches'].get(b, 0), lang)}" for b in biz.branch_names())
        return self._reply(biz, say("stock", lang, name=res["name"] + (" " + res["variant"] if res["variant"] else ""), lines=lines, total=res["total"]), lang, trace)

    def _at_branch(self, biz, kit, s, msg, lang, trace, branch):
        self._ensure_results(biz, kit, s, msg, lang, trace)
        s.branch = branch
        ids = self._pick_ids(biz, s, msg)
        if not self._named(biz, s, msg) and not s.focus:
            # "Do you have it at X?" after a list: answer with the first shown product that is there.
            for cand in ids[:4]:
                r = self._call(kit, trace, "check_stock", product_id=cand)
                if r["branches"].get(branch, 0) > 0:
                    s.focus = cand
                    return self._reply(biz, say("in_branch", lang, branch=biz.branch_label(branch, lang),
                                                n=r["branches"][branch], name=r["name"]), lang, trace)
        pid = ids[0]
        s.focus = pid
        res = self._call(kit, trace, "check_stock", product_id=pid)
        here = res["branches"].get(branch, 0)
        name = res["name"]
        if here > 0:
            return self._reply(biz, say("in_branch", lang, branch=biz.branch_label(branch, lang), n=here, name=name), lang, trace)
        tr = self._call(kit, trace, "request_transfer", product_id=pid, to_branch=branch)
        if "error" in tr:
            t = self._handoff(kit, trace, "not in stock", f"{name} needed at {branch}")
            return self._reply(biz, say("none_in_stock", lang, what=name, ticket=t), lang, trace, handoff=t)
        text = say("transfer", lang, branch=biz.branch_label(branch, lang), name=name,
                   source=biz.branch_label(tr["from"], lang), n=tr["available_at_source"], ticket=tr["task"])
        return self._reply(biz, text, lang, trace, handoff=tr["task"])

    def _qty(self, msg: str) -> int | None:
        cleaned = re.sub(r"\d{3}\s*/\s*\d{2}\s*[- ]?Z?R\s*\d{2}", " ", msg, flags=re.I)
        m = QTY.search(cleaned)
        if m:
            return int(m.group(1))
        low = cleaned.lower()
        for w, n in QTY_WORDS.items():
            if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low):
                return n
        return None

    def _order(self, biz, kit, s, msg, lang, trace):
        self._ensure_results(biz, kit, s, msg, lang, trace)
        qty = self._qty(msg)
        ids = self._pick_ids(biz, s, msg)
        named = self._named(biz, s, msg) or bool(s.focus)
        if not qty and not named:
            return self._reply(biz, say("order_which", lang), lang, trace)
        pid = ids[0]
        branch = self._branch_in(biz, msg) or s.branch or ""
        res = self._call(kit, trace, "place_order", product_id=pid, quantity=qty or 1, branch=branch)
        if "error" in res:
            p = next(p for p in biz.products() if p["id"] == pid)
            name = f'{p["brand"]} {p["model"]} {p["variant"]}'.strip()
            t = self._handoff(kit, trace, "order needs stock", f"{qty or 1} x {name}")
            return self._reply(biz, say("order_no_stock", lang, qty=qty or 1, item=name, ticket=t), lang, trace, handoff=t)
        if "total" not in res:
            return self._reply(biz, say("unsure", lang, ticket=res["order"]), lang, trace, handoff=res["order"])
        text = say("order_placed", lang, order=res["order"], branch=biz.branch_label(res["branch_id"], lang),
                   qty=res["qty"], item=res["item"], rate=money(res["rate"], res["currency"], lang),
                   total=money(res["total"], res["currency"], lang)).replace("\u2066\u2066", "\u2066").replace("\u2069\u2069", "\u2069")
        return self._reply(biz, text, lang, trace, handoff=res["order"])

    # ------------------------------------------------------------ Gemini engine
    def _gemini(self, biz: Business, kit: Toolkit, s: Session, msg: str, lang: str):
        from google import genai
        from google.genai import types

        if self._client is None:
            self._client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        price_rule = ("You may quote prices, but only exact figures returned by get_prices or search_products."
                      if biz.policies["share_prices"] else
                      "This shop does not share prices through you. Never give, estimate or hint at one; call handoff_to_staff.")
        fit_rule = "Fitment sizes vary by year and trim, so ask the customer to confirm the size on their current item." if biz.key_regex else ""
        fns = kit.as_functions()
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT.format(shop=biz.name(), industry=biz.profile["industry"]["en"],
                                                    city=biz.profile["city"], erp=biz.profile["erp"], lang=lang,
                                                    price_rule=price_rule, fit_rule=fit_rule),
            tools=list(fns.values()),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.2,
        )
        contents = [types.Content(role="user" if h["role"] == "user" else "model", parts=[types.Part(text=h["text"])])
                    for h in s.history[-8:]]
        contents.append(types.Content(role="user", parts=[types.Part(text=msg)]))
        trace, cards, handoff, allowed = [], [], None, set()
        for _ in range(5):  # at most 5 rounds of tool calls
            resp = self._client.models.generate_content(model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
                                                        contents=contents, config=config)
            calls = resp.function_calls or []
            if not calls:
                return Reply(resp.text or "", lang, "gemini", biz.slug, trace, cards, handoff), allowed
            contents.append(resp.candidates[0].content)
            parts = []
            for c in calls:
                args = dict(c.args or {})
                result = fns[c.name](**args) if c.name in fns else {"error": "unknown tool"}
                trace.append({"name": c.name, "args": args})
                if c.name == "search_products":
                    cards = result.get("products", [])
                    s.last_ids = [p["id"] for p in cards]
                    allowed |= {p["price"] for p in cards if "price" in p}
                if c.name == "get_prices":
                    allowed |= {p["price"] for p in result.get("prices", [])}
                if c.name in ("handoff_to_staff", "request_transfer"):
                    handoff = result.get("task")
                parts.append(types.Part.from_function_response(name=c.name, response={"result": result}))
            contents.append(types.Content(role="user", parts=parts))
        raise RuntimeError("too many tool rounds")
