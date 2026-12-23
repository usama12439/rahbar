import re

import pytest

from rahbar import guardrails as g
from rahbar.agent import RahbarAgent
from rahbar.lang import detect_language
from rahbar.tools import compare_tyres, find_vehicle_size, normalise_size, search_tyres


@pytest.fixture
def agent(tmp_path, monkeypatch):
    monkeypatch.setattr("rahbar.tools.LOG_DIR", tmp_path)
    return RahbarAgent("offline")


@pytest.mark.parametrize("text,lang", [
    ("I need tyres for my Corolla", "en"),
    ("مجھے کرولا کے ٹائر چاہیے", "ur"),
    ("Mujhe Civic ke liye tyre chahiye", "ur-roman"),
    ("أحتاج إطارات لسيارتي", "ar"),
])
def test_language_detection(text, lang):
    assert detect_language(text) == lang


def test_size_parsing():
    assert normalise_size("my tyre says 195 / 65 R15") == "195/65R15"
    assert normalise_size("205/55ZR16") == "205/55R16"
    assert normalise_size("no size here") is None


def test_vehicle_lookup_in_three_scripts():
    for name in ("Corolla", "کرولا", "كورولا"):
        assert find_vehicle_size(name)["sizes"] == ["195/65R15", "205/55R16"]
    assert not find_vehicle_size("spaceship")["found"]


def test_search_never_returns_prices():
    for t in search_tyres("205/55R16", in_stock_only=False, limit=50)["tyres"]:
        assert not any("price" in k for k in t)


def test_compare_needs_two():
    assert "error" in compare_tyres(["T001"])


@pytest.mark.parametrize("msg", ["how much is it?", "اس کی قیمت کیا ہے؟", "kitne ka hai?", "كم سعر الإطار؟"])
def test_price_questions_go_to_staff(agent, msg):
    r = agent.chat("s1", msg)
    assert r.handoff and r.tools[-1]["name"] == "handoff_to_staff"
    assert g.reply_is_safe(r.text)


def test_booking_goes_to_staff(agent):
    assert agent.chat("s1", "can you book them for tomorrow?").handoff


def test_full_conversation_uses_tools(agent):
    r = agent.chat("s2", "I need tyres for my Corolla")
    assert [t["name"] for t in r.tools] == ["find_vehicle_size", "search_tyres"]
    assert r.cards
    r = agent.chat("s2", "compare the first two")
    assert r.tools[0]["name"] == "compare_tyres"
    r = agent.chat("s2", "which branch has Kestrel?")
    assert re.search(r"Head Office \d+", r.text)


def test_replies_in_customer_language(agent):
    r = agent.chat("s3", "میری کرولا کے لیے ٹائر چاہیے")
    assert r.language == "ur" and "سائز" in r.text
    r = agent.chat("s4", "أحتاج إطارات لسيارة هايلكس")
    assert r.language == "ar" and "مقاس" in r.text


def test_off_topic_is_declined(agent):
    r = agent.chat("s5", "can you give me a loan?")
    assert "only help with tyres" in r.text and not r.tools


def test_personal_data_is_redacted():
    out = g.redact("call me on 0300 1234567, CNIC 35202-1234567-1, plate LEA 1234")
    assert "1234567" not in out and "LEA" not in out


def test_model_price_is_blocked():
    assert not g.reply_is_safe("This tyre is Rs 18,000 today")
    assert g.reply_is_safe("This tyre has a 60,000 km warranty")
