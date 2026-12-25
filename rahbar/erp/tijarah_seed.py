"""Builds the Al Majeed Traders demo books: about three months of invented trading.

Five businesses, as in the real group: the head office (Al Majeed Traders) buys
stock from suppliers and sends it to four shops. The shops sell to walk-in
customers for cash and to regular customers on credit (udhar), collect what is
owed, and pay their own expenses. Every entry goes through the same voucher
code staff use, so the books balance exactly.

All names, numbers and parties are made up. Brands are invented too.
"""
from __future__ import annotations

import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from .demo_seed import TYRE_BRANDS, tyre_products

BRANCHES = [
    ("amt", "Al Majeed Traders", "المجید ٹریڈرز", "المجيد للتجارة", 1, "head", "Head office and warehouse"),
    ("tyre_track", "Tyre Track", "ٹائر ٹریک", "تاير تراك", 0, "retail", "Shop"),
    ("daniyal", "Daniyal Tyres", "دانیال ٹائرز", "دانيال للإطارات", 0, "retail", "Shop"),
    ("amtyres", "Al Majeed Tyres", "المجید ٹائرز", "المجيد للإطارات", 0, "retail", "Shop"),
    ("bin_ibrahim", "Bin Ibrahim Tyres", "بن ابراہیم ٹائرز", "بن إبراهيم للإطارات", 0, "retail", "Shop"),
]
RETAIL = [b[0] for b in BRANCHES if b[5] == "retail"]
SUPPLIERS = ["Ravi Tyre Importers", "Indus Rubber Distributors", "Crescent Auto Supplies"]
CUSTOMER_NAMES = ["Rehman Autos", "City Car Care", "Faisal Motors", "Green Line Taxi Service", "Hamza Rent a Car",
                  "Bilal Workshop", "Pak Fleet Services", "Star Motors", "Al Noor Transport", "Sadiq Auto Garage",
                  "Zain Car Wash", "Usman Brothers", "Model Auto Centre", "Royal Cabs", "Tariq Service Station",
                  "Kashif Autos", "New Ravi Motors", "Speedway Workshop", "Gulberg Car Point", "Johar Auto Hub"]
EXPENSE_HEADS = [("Shop rent", 85000, "month"), ("Salaries", 140000, "month"), ("Electricity", 22000, "month"),
                 ("Fuel and delivery", 1800, "day"), ("Tea and refreshments", 600, "day")]


def _users():
    from .tijarah import AGENT_RIGHTS, ALL_RIGHTS
    shop = ["dashboard", "sales", "payments", "expenses", "reports", "ai_inbox"]
    out = [("owner", "Owner", "Admin", "amt", ALL_RIGHTS, 0),
           ("accounts", "Head office accounts", "Accountant", "amt", [r for r in ALL_RIGHTS if r != "users"], 0)]
    for bid, name, *_ in BRANCHES[1:]:
        out.append((f"mgr_{bid}", f"{name} manager", "Branch manager", bid, shop, 0))
    out.append(("rahbar", "Rahbar (AI agent)", "AI agent", "", AGENT_RIGHTS, 1))
    return out


def build(path: Path) -> Path:
    from .tijarah import SCHEMA, TijarahERP
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".building")
    if tmp.exists():
        tmp.unlink()
    db = sqlite3.connect(tmp)
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO branches VALUES (?,?,?,?,?,?,?)", BRANCHES)
    db.executemany("INSERT INTO users VALUES (?,?,?,?,?,?)",
                   [(u, n, r, b, json.dumps(rt), a) for u, n, r, b, rt, a in _users()])
    rnd = random.Random("al-majeed-traders-demo")
    brand_ids = {}
    for i, (name, (tier, origin)) in enumerate(TYRE_BRANDS.items(), 1):
        brand_ids[name] = i
        db.execute("INSERT INTO companies VALUES (?,?,?,?)", (i, name, tier, origin))
    items = []
    for n, p in enumerate(tyre_products(random.Random("tijarahos-al-majeed-tyres")), 1):
        iid = f"T{n:03d}"
        db.execute("INSERT INTO items VALUES (?,?,?,?,?,?,?,?,?,?,1)",
                   (iid, brand_ids[p["brand"]], p["model"], "tyre", p["variant"], json.dumps(p["keys"]), p["use"],
                    json.dumps(p["attrs"]), p["rate"], 4))
        items.append({"id": iid, "rate": p["rate"], "size": p["variant"], "brand": p["brand"], "model": p["model"],
                      "pop": rnd.choice([1, 1, 2, 2, 3, 4])})
    pid = 0
    parties = {}
    for bid, *_ in BRANCHES:
        if bid == "amt":
            for s in SUPPLIERS:
                pid += 1
                db.execute("INSERT INTO parties VALUES (?,?,?,?,?,?)", (pid, bid, "supplier", s, "Lahore", 30))
                parties.setdefault((bid, "supplier"), []).append(pid)
        else:
            for c in rnd.sample(CUSTOMER_NAMES, 5):
                pid += 1
                db.execute("INSERT INTO parties VALUES (?,?,?,?,?,?)", (pid, bid, "customer", c, "Lahore", 30))
                parties.setdefault((bid, "customer"), []).append(pid)
    accts = {}
    for bid, name, *_ in BRANCHES:
        db.execute("INSERT INTO accounts VALUES (?,?,?,?)", (f"cash_{bid}", bid, "cash", f"Cash · {name}"))
        bank = {"amt": "Meezan", "tyre_track": "HBL", "daniyal": "Meezan", "amtyres": "Bank Alfalah", "bin_ibrahim": "UBL"}[bid]
        db.execute("INSERT INTO accounts VALUES (?,?,?,?)", (f"bank_{bid}", bid, "bank", f"{bank} · {name}"))
        accts[bid] = (f"cash_{bid}", f"bank_{bid}")
    db.commit()
    db.close()

    erp = TijarahERP("al-majeed-tyres", tmp)
    V = lambda *a, **k: erp.create_voucher("owner", *a, check_rights=False, **k)
    end = date.today()
    start = end - timedelta(days=89)
    d0 = start.isoformat()

    # Opening: stock at the head office, cash and bank balances everywhere.
    lines = []
    for it in items:
        if it["size"] == "215/60R17":
            continue
        lines.append({"item_id": it["id"], "qty": rnd.randint(10, 26) * it["pop"] // 2 + 6,
                      "rate": round(it["rate"] * rnd.uniform(0.74, 0.79) / 10) * 10})
    V("OS", "amt", lines, vdate=d0, note="Opening stock")
    for bid, *_ in BRANCHES:
        cash, bank = accts[bid]
        # Opening money is a journal from capital, shown as a cash receipt from the owner.
        erp._x("INSERT INTO postings VALUES (0, ?, ?, ?, ?, 0)", (bid, d0, f"acct:{cash}", 150000 if bid != "amt" else 600000))
        erp._x("INSERT INTO postings VALUES (0, ?, ?, ?, ?, 0)", (bid, d0, f"acct:{bank}", 400000 if bid != "amt" else 3500000))
        erp._x("INSERT INTO postings VALUES (0, ?, ?, 'equity', 0, ?)", (bid, d0, 550000 if bid != "amt" else 4100000))

    def branch_qty(bid):
        return {r["item_id"]: r["q"] for r in erp._q("SELECT item_id, SUM(qty) AS q FROM moves WHERE branch_id = ? GROUP BY item_id", (bid,))}

    def restock_shop(bid, day):
        have = branch_qty(bid)
        head = branch_qty("amt")
        ls = []
        for it in items:
            want = 2 + it["pop"] * 2
            q = have.get(it["id"], 0)
            if q < it["pop"] + 1 and head.get(it["id"], 0) > want + 4 and rnd.random() < 0.85:
                ls.append({"item_id": it["id"], "qty": min(want, head[it["id"]] - 4)})
        if ls:
            V("TR", "amt", ls, to_branch_id=bid, vdate=day, note="Weekly stock from head office")

    def head_purchase(day):
        head = branch_qty("amt")
        ls = []
        for it in items:
            if it["size"] == "215/60R17":
                continue
            if head.get(it["id"], 0) < 10 + it["pop"] * 3:
                ls.append({"item_id": it["id"], "qty": 12 + it["pop"] * 4,
                           "rate": round(it["rate"] * rnd.uniform(0.75, 0.80) / 10) * 10})
        if ls:
            sup = rnd.choice(parties[("amt", "supplier")])
            v = V("PU", "amt", ls, party_id=sup, vdate=day, note="Supplier invoice")
            part = round(v["amount"] * rnd.choice([0, 0.2, 0.3]) / 1000) * 1000
            if part and erp._bal("amt", f"acct:{accts['amt'][1]}") > part + 1000000:
                V("BP", "amt", party_id=sup, account_id=accts["amt"][1], amount=part, vdate=day, note="Part payment")

    day = start
    for bid in RETAIL:
        restock_shop(bid, d0)
    while day <= end:
        ds = day.isoformat()
        wd = day.weekday()
        if wd == 0:
            head_purchase(ds)
        if wd in (1, 4):
            for bid in RETAIL:
                restock_shop(bid, ds)
        if day.day == 25 or (wd == 3 and rnd.random() < 0.5):
            # Head office pays suppliers.
            for sup in parties[("amt", "supplier")]:
                owed = -erp._bal("amt", f"party:{sup}")
                head_bank = erp._bal("amt", f"acct:{accts['amt'][1]}")
                if owed > 200000 and head_bank > 1500000:
                    V("BP", "amt", party_id=sup, account_id=accts["amt"][1],
                      amount=round(min(owed * rnd.uniform(0.4, 0.7), head_bank - rnd.uniform(700000, 1600000)) / 1000) * 1000,
                      vdate=ds, note="Payment to supplier")
        if wd != 4:  # shops close on Friday
            for bid in RETAIL:
                have = branch_qty(bid)
                stocked = [it for it in items if have.get(it["id"], 0) > 0]
                for _ in range(rnd.randint(1, 2) if day == end else rnd.randint(2, 5)):
                    if not stocked:
                        break
                    picks = rnd.sample(stocked, k=min(len(stocked), rnd.choice([1, 1, 1, 2])))
                    ls = []
                    for it in picks:
                        q = min(have.get(it["id"], 0), rnd.choice([1, 2, 2, 4, 4]))
                        if q > 0:
                            ls.append({"item_id": it["id"], "qty": q, "rate": it["rate"]})
                            have[it["id"]] -= q
                    if not ls:
                        continue
                    total = sum(l["qty"] * l["rate"] for l in ls)
                    if rnd.random() < 0.3:
                        cust = rnd.choice(parties[(bid, "customer")])
                        paid = round(total * rnd.choice([0, 0, 0.5]) / 100) * 100
                        V("SL", bid, ls, party_id=cust, paid=paid, account_id=accts[bid][0] if paid else None, vdate=ds)
                    else:
                        V("SL", bid, ls, paid=total, account_id=accts[bid][rnd.random() < 0.25], vdate=ds)
                    stocked = [it for it in stocked if have.get(it["id"], 0) > 0]
                cash, bank = accts[bid]
                for head, amt, freq in EXPENSE_HEADS:
                    if freq == "day":
                        V("EX", bid, account_id=cash, amount=round(amt * rnd.uniform(0.6, 1.4) / 10) * 10, head=head, vdate=ds)
                    elif day.day == 1:
                        V("EX", bid, account_id=bank, amount=amt, head=head, vdate=ds)
                if wd == 5:
                    for cust in parties[(bid, "customer")]:
                        owed = erp._bal(bid, f"party:{cust}")
                        if owed > 20000 and rnd.random() < 0.6:
                            V("CR" if rnd.random() < 0.6 else "BR", bid, party_id=cust,
                              account_id=cash if rnd.random() < 0.6 else bank,
                              amount=round(owed * rnd.uniform(0.4, 1.0) / 100) * 100, vdate=ds, note="Payment received")
                if wd in (0, 3) and day != end:
                    # Shops pay the head office for stock received, from the day's cash.
                    due = -erp._bal(bid, "due_to:amt")
                    cash_bal = erp._bal(bid, f"acct:{cash}")
                    pay = round(min(due * 0.85, cash_bal - 120000) / 1000) * 1000
                    if pay > 0:
                        _settle(erp, bid, cash, accts["amt"][1], pay, ds)
        day += timedelta(days=1)

    # A few things the demo relies on: one popular size is out at the main shop but in stock elsewhere.
    serene = erp._one("""SELECT i.id FROM items i JOIN companies c ON c.id = i.company_id
                         WHERE c.name = 'Aurion' AND i.model = 'Serene A5' AND i.size = '195/65R15'""")
    if serene:
        sid = serene["id"]
        q = erp.qty(sid, "amtyres")
        if q > 0:
            V("SL", "amtyres", [{"item_id": sid, "qty": q}], paid=q * erp._item(sid)["sale_rate"],
              account_id=accts["amtyres"][0], vdate=end.isoformat())
        if erp.qty(sid, "tyre_track") < 2:
            V("TR", "amt", [{"item_id": sid, "qty": 4}], to_branch_id="tyre_track", vdate=end.isoformat())
    # Reorder level: about two weeks of sales across the group.
    for it in items:
        sold = erp._one("""SELECT COALESCE(SUM(l.qty), 0) AS q FROM voucher_lines l JOIN vouchers v ON v.id = l.voucher_id
                           WHERE v.vtype = 'SL' AND l.item_id = ? AND v.date > date(?, '-30 day')""", (it["id"], end.isoformat()))["q"]
        erp._x("UPDATE items SET reorder_level = ? WHERE id = ?", (max(4, round(sold * 1.95)), it["id"]))
    _anomalies(erp, V, accts, end, rnd)
    erp._x("DELETE FROM userlog")
    erp.log("owner", "books opened", f"Demo books from {start:%d/%m/%Y} to {end:%d/%m/%Y}")
    erp.log("rahbar", "blocked", "Tried 'see_costs' without the right")
    erp._db.close()
    tmp.replace(path)
    return path


def _anomalies(erp, V, accts, end, rnd):
    """A few invented problems for the owner's daily brief to find, as real books always have."""
    d = lambda n: (end - timedelta(days=n)).isoformat()
    def stocked(bid, n=2):
        return [i for i in erp.items() if i["stock"].get(bid, 0) >= n]
    # 1. A shop sells below cost.
    it = max(stocked("daniyal"), key=lambda i: i["avg_cost"])
    cost = erp.avg_cost(it["id"], "daniyal")
    V("SL", "daniyal", [{"item_id": it["id"], "qty": 2, "rate": round(cost * 0.9 / 100) * 100}],
      paid=2 * round(cost * 0.9 / 100) * 100, account_id=accts["daniyal"][0], vdate=d(2))
    # 2. A big discount that still covers cost.
    it = max(stocked("bin_ibrahim", 4), key=lambda i: i["sale_rate"])
    rate = round(max(it["sale_rate"] * 0.86, erp.avg_cost(it["id"], "bin_ibrahim") * 1.02) / 100) * 100
    V("SL", "bin_ibrahim", [{"item_id": it["id"], "qty": 4, "rate": rate}], paid=4 * rate,
      account_id=accts["bin_ibrahim"][0], vdate=d(4))
    # 3. An unusual expense.
    V("EX", "tyre_track", account_id=accts["tyre_track"][0], amount=64000, head="Generator repair", vdate=d(3))
    # 4. Customers asked Rahbar for a size no branch carries, and for one that ran out at the main shop.
    rows = [(f"{d(k)} 1{k}:2{k}", f"seed{k:02d}", "205/60R16", "tyre", 0, 0) for k in (1, 1, 2, 3, 5, 6)]
    rows += [(f"{d(k)} 12:4{k}", f"seed{k + 20:02d}", "195/65R15", "tyre", 6, 1) for k in (1, 2, 4)]
    erp._db.executemany("INSERT INTO demand VALUES (?,?,?,?,?,?)", rows)
    erp._db.commit()


def _settle(erp, bid, bank_from, bank_to, amount, ds):
    """A shop pays the head office: money leaves the shop's bank and the inter-branch balance goes down."""
    with erp._lock:
        cur = erp._db.execute(
            """INSERT INTO vouchers (branch_id, vtype, vno, date, account_id, amount, note, status, created_by, created_at, source)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (bid, "BP", erp._next_no(bid, "BP"), ds, bank_from, amount, "Cash sent to head office for stock", "posted",
             "owner", ds + " 18:00", "erp"))
        vid = cur.lastrowid
        rows = [(vid, bid, ds, "due_to:amt", amount, 0), (vid, bid, ds, f"acct:{bank_from}", 0, amount),
                (vid, "amt", ds, f"acct:{bank_to}", amount, 0), (vid, "amt", ds, f"due_from:{bid}", 0, amount)]
        erp._db.executemany("INSERT INTO postings VALUES (?,?,?,?,?,?)", rows)
        erp._db.commit()
