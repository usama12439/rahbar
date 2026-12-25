"""Smart actions, the daily brief and "Ask your books"."""
from rahbar.erp import insights
from rahbar.erp.ask import ask, language
from rahbar.erp.tijarah import RightsError
import pytest


def test_brief_finds_planted_problems(erp):
    b = insights.brief(erp)
    kinds = {f["kind"] for f in b["flags"]}
    assert {"Sold below cost", "Big discount", "Unusual expense", "Customers asked, none in stock"} <= kinds
    assert b["flags"][0]["level"] == "high"


def test_reorder_uses_chat_demand_and_pending_orders(erp):
    r = insights.reorder(erp)
    assert r["suggestions"] and all(s["qty"] % 4 == 0 for s in r["suggestions"])
    assert any(s["chat_asks"] for s in r["suggestions"])
    assert r["not_stocked"][0]["key"] == "205/60R16"
    first = r["suggestions"][0]
    v = erp.smart_reorder("owner", r["supplier_id"], [{"item_id": first["item_id"], "qty": first["qty"], "rate": first["rate"]}])
    assert v["status"] == "requested" and v["vtype"] == "PU"
    assert first["item_id"] not in {s["item_id"] for s in insights.reorder(erp)["suggestions"]}
    before = erp.qty(first["item_id"], "amt")
    new = erp.approve(v["id"])
    assert new["vtype"] == "PU" and erp.qty(first["item_id"], "amt") == before + first["qty"]


def test_rebalance_transfer(erp):
    m = insights.rebalance(erp)[0]
    v = erp.smart_transfer("owner", m["item_id"], m["from"], m["to"], m["qty"])
    to_before = erp.qty(m["item_id"], m["to"])
    erp.approve(v["id"])
    assert erp.qty(m["item_id"], m["to"]) == to_before + m["qty"]


def test_recovery_messages_and_rights(erp):
    rows = insights.recovery(erp)
    assert rows and set(rows[0]["messages"]) == {"en", "ur", "ur-roman"}
    assert rows[0]["party"] in rows[0]["messages"]["ur-roman"]
    with pytest.raises(RightsError):
        erp.smart_reorder("rahbar", 1, [{"item_id": "T001", "qty": 4}])
    with pytest.raises(RightsError):
        erp.remind("rahbar", rows[0]["party_id"], "en")


@pytest.mark.parametrize("q,lang,intent", [
    ("How much profit this month?", "en", "profit"),
    ("Is mahine kitna munafa hua?", "ur-roman", "profit"),
    ("سب سے زیادہ ادھار کس کا ہے؟", "ur", "udhar"),
    ("Kya mangwana chahiye?", "ur-roman", "reorder"),
    ("How much do we owe suppliers?", "en", "payable"),
    ("What did customers ask for that we don't have?", "en", "lost"),
    ("Which shop is doing best?", "en", "compare"),
    ("How many 195/65R15 at the main shop?", "en", "stock"),
    ("كم الربح هذا الشهر؟", "ar", "profit"),
    ("من عليه أكبر ديون؟", "ar", "udhar"),
    ("ماذا يجب أن أعيد طلبه؟", "ar", "reorder"),
])
def test_ask(erp, q, lang, intent):
    a = ask(erp, q)
    assert a["lang"] == lang and a["intent"] == intent and a["source"]
    assert language(q) == lang


def test_ask_numbers_match_reports(erp):
    a = ask(erp, "Tyre Track profit last month")
    p = erp.profit("tyre_track", *a["period"])
    assert f"{p['net']:,}" in a["answer"]
