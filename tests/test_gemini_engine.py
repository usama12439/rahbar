"""Checks the Gemini tool-calling loop with a fake client (no network or key needed)."""
from types import SimpleNamespace as NS

import pytest
from google.genai import types

from rahbar import business as bz
from rahbar.agent import RahbarAgent
from rahbar.erp import TijarahOSDemo


@pytest.fixture(autouse=True)
def fresh_erp(tmp_path, monkeypatch):
    monkeypatch.setattr("rahbar.tools.LOG_DIR", tmp_path)
    bz._LOADED.clear()
    monkeypatch.setattr(bz, "connect", lambda slug: TijarahOSDemo(slug, tmp_path / f"{slug}.db"))
    yield
    bz._LOADED.clear()


class FakeModels:
    def __init__(self, script):
        self.script = list(script)

    def generate_content(self, model, contents, config):
        return self.script.pop(0)


def call(name, **args):
    content = types.Content(role="model", parts=[types.Part(function_call=types.FunctionCall(name=name, args=args))])
    return NS(function_calls=[NS(name=name, args=args)], candidates=[NS(content=content)], text=None)


def final(text):
    return NS(function_calls=None, candidates=[], text=text)


def make(monkeypatch, script):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    a = RahbarAgent("gemini")
    a._client = NS(models=FakeModels(script))
    return a


def test_gemini_runs_tools_then_answers(monkeypatch):
    a = make(monkeypatch, [call("find_fit", item="Corolla"), call("search_products", key="195/65R15"),
                           final("Here are tyres for your Corolla.")])
    r = a.chat("al-majeed-tyres", "g1", "tyres for Corolla")
    assert r.engine == "gemini" and [t["name"] for t in r.tools] == ["find_fit", "search_products"] and r.cards


def test_gemini_invented_price_falls_back_to_rules(monkeypatch):
    a = make(monkeypatch, [final("That one costs Rs 15,000.")])
    r = a.chat("al-majeed-tyres", "g2", "how much is it?")
    assert r.engine == "offline" and r.handoff


def test_gemini_may_quote_erp_prices_only(monkeypatch):
    a = make(monkeypatch, [call("search_products", key="iphone-15 usb-c", category="charger"),
                           final("The VoltEdge 30W USB-C Charger is SAR 79.")])
    assert a.chat("noor-mobile", "g3", "charger for iphone 15").engine == "gemini"
    a = make(monkeypatch, [call("search_products", key="iphone-15 usb-c", category="charger"),
                           final("The VoltEdge 30W USB-C Charger is SAR 59.")])
    assert a.chat("noor-mobile", "g4", "charger for iphone 15").engine == "offline"
