"""Ask your books: the owner asks a question in English, Urdu, Roman Urdu or Arabic and gets an answer from the ledger.

Every number comes from an ERP report (profit, position, aging, stock, vouchers); the model never makes one up.
Each answer names the report it used, so the owner can open it and check.
Works offline. This is an owner screen: it runs as the owner user, not as Rahbar.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from . import insights

URDU = re.compile(r"[\u0600-\u06FF]")
ROMAN = {"kya", "kitna", "kitni", "kitne", "hai", "hain", "ka", "ki", "ke", "mahine", "mahina", "aaj", "kal", "hafte",
         "kaun", "kon", "sab", "se", "zyada", "ziada", "batao", "bata", "mujhe", "pichle", "is", "mein", "me", "udhar",
         "udhaar", "paisa", "paise", "bikta", "bike", "dukan", "dukaan", "kahan", "kis", "kam", "hua", "huwa",
         "chahiye", "chahie", "karna", "raha", "rahi", "wala", "wali", "koi", "masla", "kitni", "hum", "hamare", "paas", "nahi", "mangwana"}

PERIODS = [
    ("today", ["today", "aaj", "آج", "اليوم"]),
    ("yesterday", ["yesterday", " kal ", "گزشتہ کل", "أمس", "امس"]),
    ("week", ["this week", "is hafte", "is hafta", "اس ہفتے", "week", "هذا الأسبوع", "الأسبوع"]),
    ("last_month", ["last month", "pichle mahine", "pichla mahina", "پچھلے مہینے", "پچھلا مہینہ", "الشهر الماضي"]),
    ("30d", ["30 days", "30 din", "last month and", "۳۰ دن", "30 دن"]),
    ("month", ["this month", "is mahine", "is mahina", "month", "mahine", "اس مہینے", "مہینے", "هذا الشهر", "الشهر"]),
]
BRANCH_WORDS = {
    "tyre_track": ["tyre track", "tire track", "track", "ٹائر ٹریک", "تاير تراك"],
    "daniyal": ["daniyal", "danyal", "دانیال", "دانيال"],
    "amtyres": ["al majeed tyres", "almajeed tyres", "al majeed tires", "main shop", "amtyres", "المجید ٹائرز", "المجيد للإطارات"],
    "bin_ibrahim": ["bin ibrahim", "ibrahim", "بن ابراہیم", "بن إبراهيم", "ابراهيم"],
    "amt": ["head office", "warehouse", "godown", "al majeed traders", "ہیڈ آفس", "گودام", "المجید ٹریڈرز", "المكتب الرئيسي", "المستودع"],
}
INTENTS = [  # first match wins, so the more specific ones come first
    ("compare", ["best shop", "best branch", "which shop", "which branch", "compare", "kaunsi dukan", "konsi dukan",
                 "kis dukan", "sab se achi", "بہترین دکان", "کون سی دکان", "موازنہ", "أفضل فرع", "أي فرع", "مقارنة"]),
    ("payable", ["payable", "supplier", "we owe", "dena hai", "dene hain", "سپلائر", "دینا", "الموردين", "المورد"]),
    ("lost", ["lost sale", "missed", "nahi tha", "not in stock", "asked for", "ask for", "don't have", "dont have",
              "do not have", "paas nahi", "مانگا", "نہیں تھا", "غير متوفر", "مفقودة", "ضائعة"]),
    ("udhar", ["udhar", "udhaar", "owe", "owes", "receivable", "credit", "baqi", "baaki", "ادھار", "باقی", "وصولی", "recover", "ديون", "مستحقات", "آجل", "يدين", "مدين"]),
    ("top", ["top", "best sell", "selling", "most sold", "zyada bik", "ziada bik", "sab se zyada", "bikta", "bikne",
             "سب سے زیادہ", "بکنے", "بکتا", "الأكثر مبيعا", "الأكثر مبيعاً"]),
    ("reorder", ["reorder", "order karna", "kya mangwana", "mangwa", "buy", "purchase", "khatam", "low stock",
                 "منگوا", "ختم", "آرڈر", "إعادة الطلب", "أعيد", "شراء", "نفاد", "أطلب"]),
    ("expense", ["expense", "kharcha", "kharche", "kharch", "spent", "خرچ", "اخراجات", "مصروفات", "مصاريف"]),
    ("cash", ["cash", "bank", "naqd", "paisa", "paise", "balance", "نقد", "بینک", "کیش", "نقداً", "النقد", "البنك", "رصيد"]),
    ("stock", ["stock", "inventory", "maal", "kitne tyre", "how many", "مال", "اسٹاک", "سٹاک", "مخزون", "المخزون"]),
    ("profit", ["profit", "munafa", "faida", "margin", "earn", "kamaya", "منافع", "فائدہ", "ربح", "أرباح", "الربح"]),
    ("sales", ["sale", "sales", "sold", "becha", "bikri", "farokht", "فروخت", "سیل", "بکری", "مبيعات", "المبيعات"]),
    ("brief", ["brief", "problem", "issue", "wrong", "masla", "masle", "gadbad", "alert", "مسئلہ", "گڑبڑ", "خلاصہ", "summary", "kya haal", "مشاكل", "مشكلة", "ملخص"]),
]

SIZE = re.compile(r"(\d{3})\s*/?\s*(\d{2})\s*r?\s*(\d{2})", re.I)


URDU_ONLY = re.compile(r"[ٹڈڑںھہےۓگچپژکیۃ]")  # letters Urdu has and Arabic does not


def language(q: str) -> str:
    if URDU.search(q):
        return "ur" if URDU_ONLY.search(q) else "ar"
    words = set(re.findall(r"[a-z]+", q.lower()))
    return "ur-roman" if len(words & ROMAN) >= 2 else "en"


def _period(q: str):
    t = date.today()
    ql = f" {q.lower()} "
    for key, words in PERIODS:
        if any(w in ql for w in words):
            break
    else:
        key = "month"
    if key == "today":
        return key, t, t
    if key == "yesterday":
        y = t - timedelta(days=1)
        return key, y, y
    if key == "week":
        return key, t - timedelta(days=t.weekday()), t
    if key == "30d":
        return key, t - timedelta(days=29), t
    if key == "last_month":
        end = t.replace(day=1) - timedelta(days=1)
        return key, end.replace(day=1), end
    return key, t.replace(day=1), t


PERIOD_NAME = {
    "en": {"today": "today", "yesterday": "yesterday", "week": "this week", "30d": "in the last 30 days",
           "last_month": "last month", "month": "this month"},
    "ur-roman": {"today": "aaj", "yesterday": "kal", "week": "is hafte", "30d": "pichle 30 din mein",
                 "last_month": "pichle mahine", "month": "is mahine"},
    "ur": {"today": "آج", "yesterday": "کل", "week": "اس ہفتے", "30d": "پچھلے 30 دن میں", "last_month": "پچھلے مہینے",
           "month": "اس مہینے"},
    "ar": {"today": "اليوم", "yesterday": "أمس", "week": "هذا الأسبوع", "30d": "في آخر 30 يوماً", "last_month": "الشهر الماضي",
           "month": "هذا الشهر"},
}


def _branch(q: str):
    ql = q.lower()
    for bid, words in BRANCH_WORDS.items():
        if any(w in ql for w in words):
            return bid
    return None


def _intent(q: str) -> str:
    ql = q.lower()
    for name, words in INTENTS:
        if any(w in ql for w in words):
            return name
    if SIZE.search(q):
        return "stock"
    return "brief"


def rs(v) -> str:
    return f"Rs {round(v):,}"


def ask(erp, question: str, lang: str | None = None) -> dict:
    q = (question or "").strip()
    if not q:
        return {"answer": "Ask about sales, profit, udhar, stock, cash or problems.", "lang": "en", "cards": [], "source": []}
    lang = lang or language(q)
    pkey, start, end = _period(q)
    bid = _branch(q)
    intent = _intent(q)
    where = erp.branch_name(bid) if bid else None
    if lang in ("ur", "ar") and bid:
        where = next((b["name_" + lang] for b in erp.branches() if b["id"] == bid), where)
    P = PERIOD_NAME[lang][pkey]
    fn = globals()[f"_a_{intent}"]
    out = fn(erp, lang, bid, where, start.isoformat(), end.isoformat(), P, q)
    out["answer"] = out["answer"][:1].upper() + out["answer"][1:]
    out.update({"lang": lang, "intent": intent, "branch": bid, "period": [start.isoformat(), end.isoformat()]})
    erp.log("owner", "asked the books", q[:120])
    return out


def T(lang, en, roman, ur, ar=None):
    return {"en": en, "ur-roman": roman, "ur": ur, "ar": ar or en}[lang]


# ------------------------------------------------------------ answers
def _a_profit(erp, lang, bid, where, s, e, P, q):
    p = erp.profit(bid, s, e)
    w = where or T(lang, "the whole group", "poore group", "پورے گروپ", "المجموعة كلها")
    ans = T(lang,
            f"{w} made a net profit of {rs(p['net'])} {P}. Sales {rs(p['sales'])}, gross profit {rs(p['gross'])} "
            f"({p['margin']}% margin), expenses {rs(p['expense_total'])}.",
            f"{w} ka {P} net munafa {rs(p['net'])} hai. Sale {rs(p['sales'])}, gross munafa {rs(p['gross'])} "
            f"({p['margin']}% margin), kharche {rs(p['expense_total'])}.",
            f"{w} کا {P} خالص منافع {rs(p['net'])} ہے۔ فروخت {rs(p['sales'])}، مجموعی منافع {rs(p['gross'])} "
            f"({p['margin']}٪ مارجن)، اخراجات {rs(p['expense_total'])}۔",
            f"صافي ربح {w} {P}: {rs(p['net'])}. المبيعات {rs(p['sales'])}، إجمالي الربح {rs(p['gross'])} "
            f"(هامش {p['margin']}٪)، المصروفات {rs(p['expense_total'])}.")
    return {"answer": ans, "cards": [["Sales", p["sales"]], ["Gross profit", p["gross"]], ["Expenses", p["expense_total"]],
                                     ["Net profit", p["net"]]],
            "source": [{"report": "Profit and loss", "view": "profit"}]}


def _a_sales(erp, lang, bid, where, s, e, P, q):
    args = [s, e] + ([bid] if bid else [])
    r = erp._one("""SELECT COALESCE(SUM(amount), 0) AS v, COUNT(*) AS n FROM vouchers WHERE vtype = 'SL' AND status = 'posted'
                    AND date BETWEEN ? AND ?""" + (" AND branch_id = ?" if bid else ""), args)
    units = erp._one("""SELECT COALESCE(SUM(l.qty), 0) AS q FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id
                        WHERE v.vtype = 'SL' AND v.status = 'posted' AND v.date BETWEEN ? AND ?"""
                     + (" AND v.branch_id = ?" if bid else ""), args)["q"]
    w = where or T(lang, "All shops", "Sab dukanon", "تمام دکانوں", "جميع الفروع")
    ans = T(lang, f"{w} sold {rs(r['v'])} {P}: {r['n']} invoices, {units} tyres.",
            f"{w} ne {P} {rs(r['v'])} ki sale ki: {r['n']} bill, {units} tyre.",
            f"{w} نے {P} {rs(r['v'])} کی فروخت کی: {r['n']} بل، {units} ٹائر۔",
            f"مبيعات {w} {P}: {rs(r['v'])} من {r['n']} فاتورة و{units} إطاراً.")
    return {"answer": ans, "cards": [["Sales", r["v"]], ["Invoices", r["n"]], ["Tyres", units]],
            "source": [{"report": "Sales register", "view": "sales"}]}


def _a_compare(erp, lang, bid, where, s, e, P, q):
    rows = []
    for b in erp.branches():
        if b["is_head"]:
            continue
        p = erp.profit(b["id"], s, e)
        rows.append({"branch": b["name_en"], "sales": p["sales"], "net": p["net"], "margin": p["margin"]})
    rows.sort(key=lambda r: -r["net"])
    best, worst = rows[0], rows[-1]
    ans = T(lang,
            f"{P.capitalize()}, {best['branch']} leads with {rs(best['net'])} net profit on {rs(best['sales'])} sales. "
            f"{worst['branch']} is last with {rs(worst['net'])}.",
            f"{P} {best['branch']} sab se aage hai: {rs(best['sales'])} sale par {rs(best['net'])} net munafa. "
            f"{worst['branch']} sab se peeche hai, {rs(worst['net'])}.",
            f"{P} {best['branch']} سب سے آگے ہے: {rs(best['sales'])} فروخت پر {rs(best['net'])} خالص منافع۔ "
            f"{worst['branch']} سب سے پیچھے ہے، {rs(worst['net'])}۔",
            f"{P} يتصدر فرع {best['branch']} بصافي ربح {rs(best['net'])} من مبيعات {rs(best['sales'])}. "
            f"وفي المرتبة الأخيرة {worst['branch']} بـ {rs(worst['net'])}.")
    return {"answer": ans, "table": {"cols": ["Shop", "Sales", "Net profit", "Margin %"],
                                     "rows": [[r["branch"], r["sales"], r["net"], r["margin"]] for r in rows]},
            "source": [{"report": "Profit and loss by shop", "view": "profit"}]}


def _a_udhar(erp, lang, bid, where, s, e, P, q):
    rows = insights.recovery(erp)
    if bid:
        rows = [r for r in rows if r["branch_id"] == bid]
    total = sum(r["balance"] for r in rows)
    over = sum(r["overdue"] for r in rows)
    top = sorted(rows, key=lambda r: -r["balance"])[:5]
    if not top:
        return {"answer": T(lang, "No customer owes money.", "Kisi customer ka udhar baqi nahi.", "کسی گاہک کا ادھار باقی نہیں۔",
                            "لا توجد ديون على العملاء."),
                "source": [{"report": "Udhar recovery", "view": "smart"}]}
    t0 = top[0]
    ans = T(lang,
            f"Customers owe {rs(total)}{' at ' + where if where else ''}; {rs(over)} of it is past the credit period. "
            f"Most: {t0['party']} ({t0['branch']}) with {rs(t0['balance'])}.",
            f"Customers ka kul udhar {rs(total)} hai{' ' + where + ' mein' if where else ''}; is mein se {rs(over)} "
            f"credit ki muddat se upar ho chuka. Sab se zyada: {t0['party']} ({t0['branch']}), {rs(t0['balance'])}.",
            f"گاہکوں کا کل ادھار {rs(total)} ہے{' ' + where + ' میں' if where else ''}؛ اس میں سے {rs(over)} "
            f"ادھار کی مدت سے اوپر ہو چکا۔ سب سے زیادہ: {t0['party']} ({t0['branch']})، {rs(t0['balance'])}۔",
            f"مستحقات العملاء{' في ' + where if where else ''}: {rs(total)}، منها {rs(over)} تجاوزت مدة الائتمان. "
            f"الأكبر: {t0['party']} ({t0['branch']}) بمبلغ {rs(t0['balance'])}.")
    return {"answer": ans, "table": {"cols": ["Customer", "Shop", "Owes", "Overdue", "Oldest bill (days)"],
                                     "rows": [[r["party"], r["branch"], r["balance"], r["overdue"], r["oldest_days"]] for r in top]},
            "source": [{"report": "Udhar recovery", "view": "smart"}, {"report": "Customer aging", "view": "customers"}]}


def _a_payable(erp, lang, bid, where, s, e, P, q):
    rows = [p for p in erp.parties("amt", "supplier")]
    total = -sum(p["balance"] for p in rows)
    ans = T(lang, f"The head office owes suppliers {rs(total)}.",
            f"Head office ne suppliers ko {rs(total)} dene hain.",
            f"ہیڈ آفس نے سپلائرز کو {rs(total)} دینے ہیں۔",
            f"المستحق للموردين على المكتب الرئيسي: {rs(total)}.")
    return {"answer": ans, "table": {"cols": ["Supplier", "We owe"], "rows": [[p["name"], -p["balance"]] for p in rows]},
            "source": [{"report": "Suppliers", "view": "suppliers"}]}


def _a_top(erp, lang, bid, where, s, e, P, q):
    rows = erp._q("""SELECT c.name || ' ' || i.model || ' ' || i.size AS name, SUM(l.qty) AS q, SUM(l.qty * l.rate) AS v,
                            SUM(l.qty * (l.rate - COALESCE(l.cost, 0))) AS g
                     FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id JOIN items i ON i.id = l.item_id
                     JOIN companies c ON c.id = i.company_id
                     WHERE v.vtype = 'SL' AND v.status = 'posted' AND v.date BETWEEN ? AND ?"""
                  + (" AND v.branch_id = ?" if bid else "") + " GROUP BY l.item_id ORDER BY q DESC, v DESC LIMIT 5",
                  [s, e] + ([bid] if bid else []))
    if not rows:
        return {"answer": T(lang, f"No sales {P}.", f"{P} koi sale nahi hui.", f"{P} کوئی فروخت نہیں ہوئی۔", f"لا مبيعات {P}."),
                "source": [{"report": "Sales register", "view": "sales"}]}
    r0 = rows[0]
    ans = T(lang, f"Best seller {P}{' at ' + where if where else ''}: {r0['name']}, {r0['q']} tyres for {rs(r0['v'])}.",
            f"{P}{' ' + where + ' mein' if where else ''} sab se zyada bikne wala: {r0['name']}, {r0['q']} tyre, {rs(r0['v'])}.",
            f"{P}{' ' + where + ' میں' if where else ''} سب سے زیادہ بکنے والا: {r0['name']}، {r0['q']} ٹائر، {rs(r0['v'])}۔",
            f"الأكثر مبيعاً {P}{' في ' + where if where else ''}: {r0['name']}، {r0['q']} إطارات بقيمة {rs(r0['v'])}.")
    return {"answer": ans, "table": {"cols": ["Item", "Tyres", "Sales", "Gross profit"],
                                     "rows": [[r["name"], r["q"], round(r["v"]), round(r["g"])] for r in rows]},
            "source": [{"report": "Sales register", "view": "sales"}]}


def _a_reorder(erp, lang, bid, where, s, e, P, q):
    r = insights.reorder(erp)
    sug = r["suggestions"]
    if not sug:
        return {"answer": T(lang, "Nothing needs buying yet.", "Abhi kuch mangwane ki zaroorat nahi.", "ابھی کچھ منگوانے کی ضرورت نہیں۔",
                            "لا حاجة للشراء الآن."),
                "source": [{"report": "Smart reorder", "view": "smart"}]}
    s0 = sug[0]
    ans = T(lang, f"{len(sug)} items should be bought, about {rs(r['total'])} in all. Most urgent: {s0['name']}, {s0['why']}.",
            f"{len(sug)} items mangwane chahiye, kul taqreeban {rs(r['total'])}. Sab se pehle: {s0['name']} "
            f"({s0['per_day']} roz bikta hai, {s0['days_left']} din ka maal bacha hai).",
            f"{len(sug)} آئٹمز منگوانے چاہییں، کل تقریباً {rs(r['total'])}۔ سب سے پہلے: {s0['name']} "
            f"(روزانہ {s0['per_day']} بکتا ہے، {s0['days_left']} دن کا مال باقی ہے)۔",
            f"يجب شراء {len(sug)} أصناف بحوالي {rs(r['total'])}. الأكثر إلحاحاً: {s0['name']} "
            f"(يُباع {s0['per_day']} يومياً، ويكفي المخزون {s0['days_left']} يوماً).")
    return {"answer": ans, "table": {"cols": ["Item", "Stock", "Days left", "Buy", "Amount"],
                                     "rows": [[x["name"], x["stock"], x["days_left"], x["qty"], x["amount"]] for x in sug[:6]]},
            "source": [{"report": "Smart reorder", "view": "smart"}]}


def _a_lost(erp, lang, bid, where, s, e, P, q):
    l = insights.lost_sales(erp)
    if not l["asks"]:
        return {"answer": T(lang, "No customer asked for something we did not have.", "Koi aisi cheez nahi mangi gayi jo hamare paas na ho.",
                            "کوئی ایسی چیز نہیں مانگی گئی جو ہمارے پاس نہ ہو۔", "لم يطلب أي عميل شيئاً غير متوفر لدينا."),
                "source": [{"report": "Chat demand", "view": "agent"}]}
    k = l["items"][0]
    ans = T(lang, f"Customers asked Rahbar {l['asks']} times for tyres no branch has. Top: {k['query_key']} ({k['asks']} asks). "
                  f"Rough value of those missed sales: {rs(l['estimated_value'])}.",
            f"Customers ne Rahbar se {l['asks']} dafa woh tyre mange jo kisi branch mein nahi. Sab se zyada: {k['query_key']} "
            f"({k['asks']} dafa). Andaazan {rs(l['estimated_value'])} ki sale reh gayi.",
            f"گاہکوں نے رہبر سے {l['asks']} دفعہ وہ ٹائر مانگے جو کسی برانچ میں نہیں۔ سب سے زیادہ: {k['query_key']} "
            f"({k['asks']} دفعہ)۔ اندازاً {rs(l['estimated_value'])} کی فروخت رہ گئی۔",
            f"طلب العملاء من رهبر {l['asks']} مرات إطارات غير متوفرة في أي فرع. الأكثر طلباً: {k['query_key']} "
            f"({k['asks']} مرات). قيمة المبيعات الضائعة تقريباً: {rs(l['estimated_value'])}.")
    return {"answer": ans, "table": {"cols": ["Size", "Asks"], "rows": [[x["query_key"], x["asks"]] for x in l["items"]]},
            "source": [{"report": "Chat demand", "view": "agent"}]}


def _a_expense(erp, lang, bid, where, s, e, P, q):
    p = erp.profit(bid, s, e)
    ex = sorted(p["expenses"].items(), key=lambda kv: -kv[1])
    top = ex[0] if ex else ("-", 0)
    ans = T(lang, f"Expenses {P}{' at ' + where if where else ''}: {rs(p['expense_total'])}. Biggest: {top[0]} {rs(top[1])}.",
            f"{P}{' ' + where + ' ke' if where else ''} kharche: {rs(p['expense_total'])}. Sab se bara: {top[0]} {rs(top[1])}.",
            f"{P}{' ' + where + ' کے' if where else ''} اخراجات: {rs(p['expense_total'])}۔ سب سے بڑا: {top[0]} {rs(top[1])}۔",
            f"المصروفات {P}{' في ' + where if where else ''}: {rs(p['expense_total'])}. أكبرها: {top[0]} {rs(top[1])}.")
    return {"answer": ans, "table": {"cols": ["Head", "Amount"], "rows": [[k, v] for k, v in ex]},
            "source": [{"report": "Profit and loss", "view": "profit"}]}


def _a_cash(erp, lang, bid, where, s, e, P, q):
    accts = erp.accounts(bid)
    cash = sum(a["balance"] for a in accts if a["kind"] == "cash")
    bank = sum(a["balance"] for a in accts if a["kind"] == "bank")
    w = where or T(lang, "Across the group", "Poore group mein", "پورے گروپ میں", "في المجموعة كلها")
    ans = T(lang, f"{w}: {rs(cash)} cash in hand and {rs(bank)} in the bank.",
            f"{w}: {rs(cash)} cash haath mein aur {rs(bank)} bank mein.",
            f"{w}: {rs(cash)} نقد اور {rs(bank)} بینک میں۔",
            f"{w}: {rs(cash)} نقداً و{rs(bank)} في البنك.")
    return {"answer": ans, "table": {"cols": ["Account", "Balance"], "rows": [[a["name"], a["balance"]] for a in accts]},
            "source": [{"report": "Cash book", "view": "cashbook"}]}


def _a_stock(erp, lang, bid, where, s, e, P, q):
    m = SIZE.search(q)
    items = erp.items()
    if m:
        size = f"{m.group(1)}/{m.group(2)}R{m.group(3)}"
        hit = [i for i in items if i["size"] == size]
        if not hit:
            return {"answer": T(lang, f"We do not stock {size}.", f"{size} hamare paas nahi rakhte.", f"{size} ہمارے پاس نہیں۔",
                                f"المقاس {size} غير متوفر لدينا."),
                    "source": [{"report": "Stock", "view": "stock"}]}
        units = sum((i["stock"].get(bid, 0) if bid else i["total"]) for i in hit)
        ans = T(lang, f"{units} tyres in {size}{' at ' + where if where else ' across all branches'}, {len(hit)} models.",
                f"{size} ke {units} tyre hain{' ' + where + ' mein' if where else ' sab branches mein'}, {len(hit)} models.",
                f"{size} کے {units} ٹائر ہیں{' ' + where + ' میں' if where else ' تمام برانچوں میں'}، {len(hit)} ماڈل۔",
                f"لدينا {units} إطاراً بمقاس {size}{' في ' + where if where else ' في جميع الفروع'}، من {len(hit)} طرازات.")
        return {"answer": ans, "table": {"cols": ["Item"] + [b["name_en"] for b in erp.branches()],
                                         "rows": [[i["name"]] + [i["stock"].get(b["id"], 0) for b in erp.branches()] for i in hit]},
                "source": [{"report": "Stock", "view": "stock"}]}
    units = sum((i["stock"].get(bid, 0) if bid else i["total"]) for i in items)
    value = sum((i["stock"].get(bid, 0) * erp.avg_cost(i["id"], bid) if bid else i["value"]) for i in items)
    ans = T(lang, f"{units} tyres in stock{' at ' + where if where else ''}, worth {rs(value)} at cost.",
            f"{units} tyre stock mein hain{' ' + where + ' mein' if where else ''}, cost par {rs(value)} ka maal.",
            f"{units} ٹائر اسٹاک میں ہیں{' ' + where + ' میں' if where else ''}، لاگت پر {rs(value)} کا مال۔",
            f"في المخزون {units} إطاراً{' في ' + where if where else ''}، قيمتها بالتكلفة {rs(value)}.")
    return {"answer": ans, "cards": [["Tyres", units], ["Value at cost", round(value)]],
            "source": [{"report": "Stock", "view": "stock"}]}


def _a_brief(erp, lang, bid, where, s, e, P, q):
    b = insights.brief(erp)
    n = len(b["flags"])
    c = b["counts"]
    high = [f for f in b["flags"] if f["level"] == "high"]
    first = (high or b["flags"] or [{"text": ""}])[0]["text"]
    ans = T(lang, f"{n} things need a look today. {first} Also: {c['reorder']} items to reorder, {c['rebalance']} stock moves "
                  f"between shops, {rs(c['overdue_value'])} udhar overdue.",
            f"Aaj {n} cheezein dekhne wali hain. {first} Iske ilawa: {c['reorder']} items mangwane hain, {c['rebalance']} "
            f"dukanon ke darmiyan maal ki adla badli, {rs(c['overdue_value'])} udhar muddat se upar.",
            f"آج {n} چیزیں دیکھنے والی ہیں۔ {first} اس کے علاوہ: {c['reorder']} آئٹمز منگوانے ہیں، {c['rebalance']} "
            f"دکانوں کے درمیان مال کی منتقلی، {rs(c['overdue_value'])} ادھار مدت سے اوپر۔",
            f"هناك {n} أمور تحتاج انتباهك اليوم. {first} أيضاً: {c['reorder']} أصناف لإعادة الطلب، {c['rebalance']} "
            f"تحويلات بين الفروع، و{rs(c['overdue_value'])} ديون متأخرة.")
    return {"answer": ans, "flags": b["flags"], "source": [{"report": "Daily brief", "view": "dashboard"},
                                                          {"report": "Smart actions", "view": "smart"}]}


SUGGESTED = {
    "en": ["How much profit this month?", "Which shop is doing best?", "Who owes us the most?", "What should I reorder?",
           "Top sellers this week at Tyre Track", "What did customers ask for that we don't have?", "Cash at Daniyal",
           "Any problems today?"],
    "ur-roman": ["Is mahine kitna munafa hua?", "Kaunsi dukan sab se achi chal rahi hai?", "Sab se zyada udhar kis ka hai?",
                 "Kya mangwana chahiye?", "Tyre Track mein is hafte sab se zyada kya bikta hai?", "Aaj koi masla hai?"],
    "ar": ["كم الربح هذا الشهر؟", "أي فرع هو الأفضل؟", "من عليه أكبر ديون؟", "ماذا يجب أن أعيد طلبه؟", "هل هناك مشاكل اليوم؟"],
    "ur": ["اس مہینے کتنا منافع ہوا؟", "سب سے زیادہ ادھار کس کا ہے؟", "آج کوئی مسئلہ ہے؟", "اس مہینے دانیال کے اخراجات"],
}
