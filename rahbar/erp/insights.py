"""Smart actions for the owner, computed from the ERP's own books.

- reorder():    what the head office should buy, from sales speed, stock cover and what customers asked Rahbar for
- rebalance():  stock that sits idle at one shop while another shop is running out
- recovery():   udhar to collect, oldest first, with a ready reminder message in English, Urdu or Roman Urdu
- brief():      the owner's daily brief: problems worth a look today (sales below cost, discounts, expense spikes,
                blocked AI attempts, stock-outs customers asked about)
- lost_sales(): what missed chat demand was worth

Nothing here changes the books. Each suggestion carries the exact voucher it would post, and staff decide.
"""
from __future__ import annotations

import math
from datetime import date, timedelta

LEAD_DAYS = 7          # days from ordering to stock arriving at the head office
COVER_DAYS = 30        # buy enough for this many days of sales
WINDOW = 30            # days of sales history used for speed


def _since(days: int) -> str:
    return (date.today() - timedelta(days=days)).isoformat()


def velocity(erp, days: int = WINDOW) -> dict:
    """Units sold per day, per item and branch, net of returns, over the last `days` days."""
    rows = erp._q("""SELECT l.item_id, v.branch_id,
                            SUM(CASE WHEN v.vtype = 'SL' THEN l.qty ELSE -l.qty END) AS q
                     FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id
                     WHERE v.vtype IN ('SL', 'SR') AND v.status = 'posted' AND v.date > ?
                     GROUP BY l.item_id, v.branch_id""", (_since(days),))
    out: dict = {}
    for r in rows:
        out.setdefault(r["item_id"], {})[r["branch_id"]] = max(r["q"], 0) / days
    return out


def _chat_asks(erp) -> dict:
    """How often customers asked Rahbar for each size key."""
    return {r["query_key"]: r["asks"] for r in erp.demand() if r["query_key"]}


def reorder(erp) -> dict:
    items = erp.items()
    speed = velocity(erp)
    asks = _chat_asks(erp)
    head = next(b["id"] for b in erp.branches() if b["is_head"])
    suppliers = erp.parties(head, "supplier")
    pending: dict = {}  # purchase orders already waiting for approval count as stock on the way
    for r in erp._q("""SELECT l.item_id, SUM(l.qty) AS q FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id
                       WHERE v.vtype = 'PU' AND v.status = 'requested' GROUP BY l.item_id"""):
        pending[r["item_id"]] = r["q"]
    out = []
    for it in items:
        it = {**it, "total": it["total"] + pending.get(it["id"], 0)}
        daily = sum(speed.get(it["id"], {}).values())
        asked = sum(n for k, n in asks.items() if k in it["keys"])
        if daily <= 0 and not asked:
            continue
        cover = it["total"] / daily if daily else math.inf
        rop = max(daily * LEAD_DAYS * 1.5, it["reorder_level"] or 0)  # lead-time demand + safety, never below the ERP's level
        if it["total"] >= rop and not (asked and it["total"] == 0):
            continue
        need = max(daily * (COVER_DAYS + LEAD_DAYS), it["reorder_level"] or 0) - it["total"]
        need = max(need, 4 if asked else 0)
        qty = int(math.ceil(need / 4.0) * 4)  # tyres sell in sets of 4
        if qty <= 0:
            continue
        rate = round(it.get("last_purchase") or it["avg_cost"] or it["sale_rate"] * 0.78)
        out.append({"item_id": it["id"], "name": it["name"], "stock": it["total"], "per_day": round(daily, 2),
                    "days_left": None if cover == math.inf else round(cover, 1), "reorder_point": round(rop, 1),
                    "chat_asks": asked, "qty": qty, "rate": rate, "amount": qty * rate,
                    "why": _why_reorder(daily, cover, asked)})
    out.sort(key=lambda r: (r["days_left"] if r["days_left"] is not None else 999, -r["chat_asks"]))
    missing = [{"key": k, "asks": n} for k, n in asks.items()
               if not any(k in it["keys"] for it in items)]
    return {"suggestions": out, "total": sum(r["amount"] for r in out), "lead_days": LEAD_DAYS,
            "cover_days": COVER_DAYS, "supplier_id": suppliers[0]["id"] if suppliers else None,
            "suppliers": [{"id": s["id"], "name": s["name"]} for s in suppliers], "head": head,
            "not_stocked": sorted(missing, key=lambda r: -r["asks"])}


def _why_reorder(daily, cover, asked):
    parts = []
    if daily:
        parts.append(f"sells {daily:.1f} a day" + ("" if cover == math.inf else f", about {cover:.0f} days left"))
    if asked:
        parts.append(f"customers asked Rahbar {asked} time{'s' if asked != 1 else ''}")
    return "; ".join(parts)


def rebalance(erp) -> list[dict]:
    speed = velocity(erp)
    shops = [b["id"] for b in erp.branches() if not b["is_head"]]
    asked = {(r["item_id"], r["to_branch_id"]) for r in erp._q(
        """SELECT l.item_id, v.to_branch_id FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id
           WHERE v.vtype = 'TR' AND v.status = 'requested'""")}
    out = []
    for it in erp.items():
        sp = speed.get(it["id"], {})
        cover = {}
        for b in shops:
            q, d = it["stock"].get(b, 0), sp.get(b, 0)
            cover[b] = (q / d) if d else (math.inf if q else 0)
        givers = [b for b in shops if it["stock"].get(b, 0) >= 4 and cover[b] > 45]
        takers = [b for b in shops if sp.get(b, 0) > 0 and cover[b] < 10]
        for t in takers:
            if (it["id"], t) in asked:
                continue
            if not givers:
                break
            g = max(givers, key=lambda b: cover[b])
            spare = it["stock"].get(g, 0) - int(sp.get(g, 0) * COVER_DAYS)
            want = int(math.ceil(sp[t] * COVER_DAYS)) - it["stock"].get(t, 0)
            qty = min(spare, want)
            if qty >= 2:
                out.append({"item_id": it["id"], "name": it["name"], "from": g, "to": t, "qty": int(qty),
                            "from_days": None if cover[g] == math.inf else round(cover[g]),
                            "to_days": round(cover[t], 1), "from_stock": it["stock"].get(g, 0),
                            "to_stock": it["stock"].get(t, 0),
                            "value": round(qty * erp.avg_cost(it["id"], g))})
                givers.remove(g)
    for r in out:
        r["from_name"], r["to_name"] = erp.branch_name(r["from"]), erp.branch_name(r["to"])
    return sorted(out, key=lambda r: r["to_days"])


REMINDER = {
    "en": "Assalam-o-Alaikum {name}. A friendly reminder from {shop}: Rs {amount} is due on your account, the oldest part for {days} days. Please clear it when you can. Thank you.",
    "ur-roman": "Assalam-o-Alaikum {name}. {shop} ki taraf se yaad-dehani: aap ke khate mein Rs {amount} baqi hain, sab se purani raqam {days} din se. Meharbani kar ke jald ada kar dein. Shukriya.",
    "ur": "السلام علیکم {name}۔ {shop} کی طرف سے یاد دہانی: آپ کے کھاتے میں {amount} روپے باقی ہیں، سب سے پرانی رقم {days} دن سے۔ مہربانی کر کے جلد ادا کر دیں۔ شکریہ۔",
}


def recovery(erp) -> list[dict]:
    out = []
    t = date.today()
    for b in erp.branches():
        if b["is_head"]:
            continue
        for p in erp.parties(b["id"], "customer"):
            if p["balance"] <= 0:
                continue
            sales = erp._q("""SELECT date, amount - paid AS due FROM vouchers WHERE party_id = ? AND vtype = 'SL'
                                AND status = 'posted' ORDER BY date DESC, id DESC""", (p["id"],))
            left, oldest, overdue = p["balance"], None, 0.0
            for sv in sales:  # payments clear the oldest bills first, so what is left is the newest bills
                if left <= 0:
                    break
                part = min(left, sv["due"])
                if part > 0:
                    oldest = sv["date"]
                    if (t - date.fromisoformat(sv["date"])).days > (p["credit_days"] or 30):
                        overdue += part
                left -= part
            last_pay = erp._one("""SELECT MAX(date) AS d FROM vouchers WHERE party_id = ? AND vtype IN ('CR', 'BR')
                                   AND status = 'posted'""", (p["id"],))["d"]
            days = (t - date.fromisoformat(oldest)).days if oldest else 0
            since_pay = (t - date.fromisoformat(last_pay)).days if last_pay else 999
            score = min(100, round(max(days - (p["credit_days"] or 30), 0) * 1.1 + min(since_pay, 60) * 0.6 + overdue / 15000))
            level = "high" if score >= 60 else "medium" if score >= 30 else "low"
            vals = {"name": p["name"], "shop": b["name_en"], "amount": f"{p['balance']:,}", "days": days}
            out.append({"party_id": p["id"], "party": p["name"], "branch_id": b["id"], "branch": b["name_en"],
                        "balance": p["balance"], "overdue": round(overdue), "credit_days": p["credit_days"], "oldest_days": days,
                        "days_since_payment": None if since_pay == 999 else since_pay,
                        "risk": score, "level": level,
                        "messages": {k: v.format(**vals) for k, v in REMINDER.items()}})
    return sorted(out, key=lambda r: -r["risk"])


def lost_sales(erp) -> dict:
    rows = [r for r in erp.demand() if not r["in_stock"]]
    rates = [i["sale_rate"] for i in erp.items()]
    avg = sum(rates) / len(rates) if rates else 0
    asks = sum(r["asks"] for r in rows)
    return {"asks": asks, "estimated_value": round(asks * avg * 4 * 0.4), "items": rows,
            "note": "Estimate: each missed ask as a set of 4 at the average rate, 40% of them likely to buy."}


def brief(erp) -> dict:
    """Things worth the owner's attention today, most serious first."""
    flags = []
    since = _since(14)
    below = erp._q("""SELECT v.id, v.vtype || '-' || v.vno AS code, v.date, b.name_en AS branch,
                             c.name || ' ' || i.model || ' ' || i.size AS item, l.qty, l.rate, l.cost
                      FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id JOIN items i ON i.id = l.item_id
                      JOIN companies c ON c.id = i.company_id JOIN branches b ON b.id = v.branch_id
                      WHERE v.vtype = 'SL' AND v.status = 'posted' AND v.date >= ? AND l.cost IS NOT NULL
                        AND l.rate < l.cost ORDER BY v.date DESC LIMIT 5""", (since,))
    for r in below:
        loss = round((r["cost"] - r["rate"]) * r["qty"])
        flags.append({"level": "high", "kind": "Sold below cost", "voucher_id": r["id"],
                      "text": f"{r['code']} at {r['branch']} on {r['date']}: {r['qty']} x {r['item']} at {r['rate']:,.0f}, "
                              f"cost {r['cost']:,.0f}. Loss {loss:,}."})
    disc = erp._q("""SELECT v.id, v.vtype || '-' || v.vno AS code, v.date, b.name_en AS branch, l.rate, i.sale_rate,
                            c.name || ' ' || i.model || ' ' || i.size AS item, l.qty
                     FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id JOIN items i ON i.id = l.item_id
                     JOIN companies c ON c.id = i.company_id JOIN branches b ON b.id = v.branch_id
                     WHERE v.vtype = 'SL' AND v.status = 'posted' AND v.date >= ? AND l.rate < i.sale_rate * 0.95
                       AND (l.cost IS NULL OR l.rate >= l.cost) ORDER BY v.date DESC LIMIT 5""", (since,))
    for r in disc:
        pct = round(100 * (1 - r["rate"] / r["sale_rate"]))
        flags.append({"level": "medium", "kind": "Big discount", "voucher_id": r["id"],
                      "text": f"{r['code']} at {r['branch']} on {r['date']}: {r['item']} sold {pct}% under the fixed rate."})
    # Expense spikes: one expense more than 3 times the usual for its head and branch.
    spikes = erp._q("""SELECT v.id, v.vtype || '-' || v.vno AS code, v.date, v.head, v.amount, b.name_en AS branch,
                              (SELECT AVG(x.amount) FROM vouchers x WHERE x.vtype = 'EX' AND x.branch_id = v.branch_id
                                 AND x.id != v.id AND x.date > date(v.date, '-60 day')) AS usual
                       FROM vouchers v JOIN branches b ON b.id = v.branch_id
                       WHERE v.vtype = 'EX' AND v.status = 'posted' AND v.date >= ? ORDER BY v.amount DESC LIMIT 40""", (since,))
    monthly = {"Shop rent", "Salaries", "Electricity"}
    for r in spikes:
        if r["head"] in monthly or not r["usual"]:
            continue
        if r["amount"] > 3 * r["usual"] and r["amount"] >= 20000:
            flags.append({"level": "medium", "kind": "Unusual expense", "voucher_id": r["id"],
                          "text": f"{r['code']} at {r['branch']} on {r['date']}: {r['head']} {r['amount']:,.0f}, "
                                  f"about {r['amount'] / r['usual']:.0f} times the usual expense."})
    blocked = erp._q("SELECT time, detail FROM userlog WHERE user_id = 'rahbar' AND action = 'blocked' ORDER BY rowid DESC LIMIT 3")
    for r in blocked:
        flags.append({"level": "low", "kind": "AI stopped by rights", "text": f"{r['time']}: Rahbar {r['detail'].lower()}. The ERP refused it."})
    for r in lost_sales(erp)["items"][:3]:
        flags.append({"level": "medium", "kind": "Customers asked, none in stock",
                      "text": f"{r['query_key']} was asked for {r['asks']} time{'s' if r['asks'] != 1 else ''} in chat. No branch has it."})
    neg = [a for a in erp.accounts() if a["balance"] < 0]
    for a in neg:
        flags.append({"level": "high", "kind": "Negative balance", "text": f"{a['name']} is below zero: {a['balance']:,}."})
    order = {"high": 0, "medium": 1, "low": 2}
    flags.sort(key=lambda f: order[f["level"]])
    ro = reorder(erp)
    rb = rebalance(erp)
    rc = recovery(erp)
    return {"flags": flags, "counts": {"reorder": len(ro["suggestions"]), "reorder_value": ro["total"],
                                       "rebalance": len(rb), "rebalance_value": sum(r["value"] for r in rb),
                                       "overdue": sum(1 for r in rc if r["overdue"] > 0),
                                       "overdue_value": sum(r["overdue"] for r in rc)}}
