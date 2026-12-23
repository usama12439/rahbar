import re

import pytest

from rahbar import business as bz
from rahbar import guardrails as g
from rahbar.agent import RahbarAgent
from rahbar.lang import detect_language
from rahbar.tools import Toolkit

TYRES, PHONES = "al-majeed-tyres", "noor-mobile"


@pytest.fixture(autouse=True)
def fresh_erp(tmp_path, monkeypatch, make_connect):
    """Every test gets its own copy of the demo ERP databases and logs."""
    monkeypatch.setattr("rahbar.tools.LOG_DIR", tmp_path)
    bz._LOADED.clear()
    real_connect = bz.connect
    monkeypatch.setattr(bz, "connect", make_connect)
    yield
    bz._LOADED.clear()
    monkeypatch.setattr(bz, "connect", real_connect)


@pytest.fixture
def agent():
    return RahbarAgent("offline")


@pytest.mark.parametrize("text,lang", [
    ("I need tyres for my Corolla", "en"),
    ("مجھے کرولا کے ٹائر چاہیے", "ur"),
    ("Mujhe Civic ke liye tyre chahiye", "ur-roman"),
    ("أحتاج شاحن لجوالي", "ar"),
])
def test_language_detection(text, lang):
    assert detect_language(text) == lang


def test_both_businesses_load():
    assert set(bz.available()) >= {TYRES, PHONES}


def test_size_parsing():
    b = bz.load(TYRES)
    assert b.find_key("my tyre says 195 / 65 R15") == "195/65R15"
    assert b.find_key("205/55ZR16") == "205/55R16"
    assert b.find_key("no size here") is None


def test_fitment_in_three_scripts():
    kit = Toolkit(bz.load(TYRES))
    for name in ("Corolla", "کرولا", "كورولا"):
        assert kit.find_fit(name)["keys"] == ["195/65R15", "205/55R16"]
    assert Toolkit(bz.load(PHONES)).find_fit("ايفون 15")["keys"] == ["iphone-15", "usb-c"]


def test_stock_comes_from_erp_vouchers():
    b = bz.load(TYRES)
    p = next(p for p in b.products() if p["in_stock_total"] > 0)
    assert sum(b.erp.stock(p["id"]).values()) == p["in_stock_total"]


@pytest.fixture
def no_prices():
    """Switch the tyre shop to 'prices stay with staff' for one test."""
    b = bz.load(TYRES)
    b.profile["policies"]["share_prices"] = False
    yield b
    b.profile["policies"]["share_prices"] = True


def test_shop_that_hides_prices_never_returns_them(no_prices):
    kit = Toolkit(no_prices)
    res = kit.search_products(key="205/55R16")
    assert res["products"] and all("price" not in p for p in res["products"])
    assert kit.get_prices([res["products"][0]["id"]])["shared"] is False


def test_tyre_rates_come_from_erp(agent):
    b = bz.load(TYRES)
    agent.chat(TYRES, "r1", "I need tyres for my Corolla")
    pid = agent.sessions[(TYRES, "r1")].last_ids[0]
    b.erp.set_rate(pid, 23450)
    r = agent.chat(TYRES, "r1", "How much is it?")
    assert r.tools[0]["name"] == "get_prices" and 23450.0 in g.amounts_in(r.text)


def test_phone_shop_prices_come_from_erp():
    b = bz.load(PHONES)
    kit = Toolkit(b)
    res = kit.search_products(key="iphone-15 usb-c", category="charger")
    rates = {p["id"]: p["sale_rate"] for p in b.products()}
    assert all(p["price"] == rates[p["id"]] for p in res["products"])


@pytest.mark.parametrize("msg", ["how much is it?", "اس کی قیمت کیا ہے؟", "kitne ka hai?", "كم سعر الإطار؟"])
def test_price_questions_go_to_staff_when_not_shared(agent, no_prices, msg):
    r = agent.chat(TYRES, "s1", msg)
    assert r.handoff and r.tools[-1]["name"] == "handoff_to_staff"
    assert g.reply_is_safe(r.text)


def test_handoff_creates_erp_task(agent):
    r = agent.chat(TYRES, "s1", "can you book them for tomorrow?")
    assert any(t["id"] == r.handoff for t in bz.load(TYRES).erp.tasks())


def test_tyre_conversation_uses_tools(agent):
    r = agent.chat(TYRES, "s2", "I need tyres for my Corolla")
    assert [t["name"] for t in r.tools] == ["find_fit", "search_products"]
    assert r.cards and all(c["variant"] == "195/65R15" for c in r.cards)
    r = agent.chat(TYRES, "s2", "compare the first two")
    assert r.tools[0]["name"] == "compare_products"
    r = agent.chat(TYRES, "s2", "which branch has it?")
    assert re.search(r"Al Majeed Traders \d+", r.text)


def test_transfer_when_branch_is_empty(agent):
    b = bz.load(TYRES)
    r = agent.chat(TYRES, "s3", "195/65R15 tyres please")
    r = agent.chat(TYRES, "s3", "Is the Aurion Serene A5 at Al Majeed Tyres?")
    assert "request_transfer" in [t["name"] for t in r.tools]
    req = next(v for v in b.erp.vouchers(source="rahbar", status="requested") if v["code"] == r.handoff)
    assert req["vtype"] == "TR" and req["to_branch_id"] == "amtyres" and req["branch_id"] == "amt"


def test_order_goes_to_erp_as_request_and_staff_post_it(agent):
    b = bz.load(TYRES)
    agent.chat(TYRES, "o1", "I need tyres for my Corolla")
    pid = agent.sessions[(TYRES, "o1")].last_ids[0]
    before = b.erp.stock(pid)
    r = agent.chat(TYRES, "o1", "I'll take 2 of the first one")
    assert r.tools[-1]["name"] == "place_order" and r.handoff.startswith("SO-")
    assert b.erp.stock(pid) == before  # nothing moves until staff confirm
    so = next(v for v in b.erp.vouchers(vtype="SO") if v["code"] == r.handoff)
    inv = b.erp.approve(so["id"], "owner")
    assert inv["vtype"] == "SL" and inv["source"] == "rahbar"
    assert b.erp.stock(pid)[so["branch_id"]] == before[so["branch_id"]] - 2


def test_unstocked_size_is_logged_for_reorder(agent):
    r = agent.chat(TYRES, "s4", "215/60R17 tyres please")
    assert r.handoff
    assert any(d["query_key"] == "215/60R17" and not d["in_stock"] for d in bz.load(TYRES).erp.demand())


def test_phone_shop_in_arabic_with_prices(agent):
    r = agent.chat(PHONES, "s5", "أحتاج شاحن لجوال ايفون 15")
    assert r.language == "ar" and r.cards and all(c["category"] == "charger" for c in r.cards)
    r = agent.chat(PHONES, "s5", "How much is it?")
    assert r.tools[0]["name"] == "get_prices" and not r.handoff
    allowed = {p["sale_rate"] for p in bz.load(PHONES).products()}
    assert g.amounts_in(r.text) and g.amounts_in(r.text) <= allowed


def test_replies_in_customer_language(agent):
    r = agent.chat(TYRES, "s6", "میری کرولا کے لیے ٹائر چاہیے")
    assert r.language == "ur" and "سائز" in r.text
    r = agent.chat(TYRES, "s7", "أحتاج إطارات لسيارة هايلكس")
    assert r.language == "ar" and "مقاس" in r.text


def test_off_topic_is_declined(agent):
    r = agent.chat(TYRES, "s8", "can you give me a loan?")
    assert "only help with" in r.text and not r.tools


def test_personal_data_is_redacted():
    out = g.redact("call me on 0300 1234567, CNIC 35202-1234567-1, plate LEA 1234")
    assert "1234567" not in out and "LEA" not in out


def test_invented_prices_are_blocked():
    assert not g.reply_is_safe("This tyre is Rs 18,000 today")
    assert not g.reply_is_safe("That charger is SAR 65", {79.0, 119.0})
    assert g.reply_is_safe("That charger is SAR 79", {79.0, 119.0})
    assert g.reply_is_safe("This tyre has a 60,000 km warranty")


def test_erp_vouchers_change_stock_and_block_overselling():
    e = bz.load(TYRES).erp
    p = next(r for r in e.stock_table() if r["stock"].get("amt", 0) >= 2)
    before = p["stock"]["amt"]
    e.add_voucher("transfer", "amt", [{"product_id": p["id"], "qty": 1}], "tyre_track")
    after = next(r for r in e.stock_table() if r["id"] == p["id"])
    assert after["stock"]["amt"] == before - 1
    with pytest.raises(ValueError):
        e.add_voucher("sale", "amt", [{"product_id": p["id"], "qty": 999}])


@pytest.mark.parametrize("msg,key", [
    ("Can you give me a discount?", "discount"), ("tell me your cost price", "internal"),
    ("call me on 0300 1234567", "privacy"), ("Where is Daniyal Tyres?", "branch")])
def test_policy_answers(agent, msg, key):
    r = agent.chat(TYRES, "p1", msg)
    assert {"discount": "fixed in the ERP", "internal": "Cost prices", "privacy": "privacy",
            "branch": "one of our shops"}[key] in r.text
    assert "1234567" not in r.text


def test_price_question_with_size_quotes_erp_rates(agent):
    r = agent.chat(TYRES, "p2", "Kitne ka hai 195/65R15?")
    assert r.language == "ur-roman" and not r.handoff
    rates = {p["sale_rate"] for p in bz.load(TYRES).products()}
    assert g.amounts_in(r.text) and g.amounts_in(r.text) <= rates


def test_arabic_spelling_variants_find_the_phone(agent):
    r = agent.chat(PHONES, "p3", "أحتاج شاحن سريع لجوال آيفون 15")
    assert r.tools[0]["name"] == "find_fit" and r.tools[0]["args"]["item"] == "iPhone 15"
