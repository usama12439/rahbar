"""Checks the Gemini tool-calling loop with a fake client (no network or key needed)."""
from types import SimpleNamespace as NS

from google.genai import types

from rahbar.agent import RahbarAgent


class FakeModels:
    def __init__(self, script):
        self.script = list(script)

    def generate_content(self, model, contents, config):
        return self.script.pop(0)


def call(name, **args):
    fc = NS(name=name, args=args)
    content = types.Content(role="model", parts=[types.Part(function_call=types.FunctionCall(name=name, args=args))])
    return NS(function_calls=[fc], candidates=[NS(content=content)], text=None)


def final(text):
    return NS(function_calls=None, candidates=[], text=text)


def make(monkeypatch, tmp_path, script):
    monkeypatch.setattr("rahbar.tools.LOG_DIR", tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    a = RahbarAgent("gemini")
    a._client = NS(models=FakeModels(script))
    return a


def test_gemini_runs_tools_then_answers(monkeypatch, tmp_path):
    a = make(monkeypatch, tmp_path, [
        call("find_vehicle_size", vehicle="Corolla"),
        call("search_tyres", size="195/65R15"),
        final("Here are four tyres for your Corolla."),
    ])
    r = a.chat("g1", "tyres for Corolla")
    assert r.engine == "gemini"
    assert [t["name"] for t in r.tools] == ["find_vehicle_size", "search_tyres"]
    assert r.cards


def test_gemini_price_reply_falls_back_to_rules(monkeypatch, tmp_path):
    a = make(monkeypatch, tmp_path, [final("That one costs Rs 15,000.")])
    r = a.chat("g2", "how much is it?")
    assert r.engine == "offline" and r.handoff
