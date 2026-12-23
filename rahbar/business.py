"""Business profiles: everything that makes Rahbar specific to one shop.

A profile says what the shop sells, how to recognise what a customer needs
(a tyre size, a phone model, a product category), which product facts to
compare, and the shop's rules on prices and bookings. Adding a new business
means adding a folder here and connecting its ERP; the agent code stays the same.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from .erp import ERPConnector, connect

HERE = Path(__file__).parent / "businesses"


@dataclass
class Business:
    slug: str
    profile: dict
    fitment: list[dict]
    erp: ERPConnector
    _cache: dict = field(default_factory=dict)

    @property
    def policies(self) -> dict:
        return self.profile["policies"]

    def name(self, lang: str = "en") -> str:
        return self.profile["name"].get(lang, self.profile["name"]["en"])

    def text(self, key: str, lang: str) -> str:
        return self.profile["text"][key][lang]

    @cached_property
    def key_regex(self):
        rx = self.profile.get("key_regex")
        return re.compile(rx, re.I) if rx else None

    def find_key(self, msg: str) -> str | None:
        if not self.key_regex:
            return None
        m = self.key_regex.search(msg)
        return self.profile["key_format"].format(*m.groups()) if m else None

    def find_category(self, msg: str) -> str | None:
        low = msg.lower()
        for cat, cfg in self.profile["categories"].items():
            if any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low) for w in cfg["words"]):
                return cat
        return None

    def products(self) -> list[dict]:
        return self.erp.products()

    def branch_names(self) -> dict[str, dict]:
        return {b["id"]: b for b in self.erp.branches()}

    def branch_label(self, branch_id: str, lang: str) -> str:
        b = self.branch_names()[branch_id]
        return {"ur": b["name_ur"], "ar": b["name_ar"]}.get(lang, b["name_en"])


_LOADED: dict[str, Business] = {}


def available() -> list[str]:
    return sorted(p.name for p in HERE.iterdir() if (p / "profile.json").exists())


def load(slug: str) -> Business:
    if slug not in _LOADED:
        folder = HERE / slug
        if not (folder / "profile.json").exists():
            raise KeyError(slug)
        _LOADED[slug] = Business(
            slug=slug,
            profile=json.loads((folder / "profile.json").read_text(encoding="utf-8")),
            fitment=json.loads((folder / "fitment.json").read_text(encoding="utf-8"))["items"],
            erp=connect(slug),
        )
    return _LOADED[slug]
