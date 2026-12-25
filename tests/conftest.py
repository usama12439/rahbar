"""Shared test setup: the full ERP books are built once, and each test works on its own copy."""
import shutil

import pytest

from rahbar.erp import FULL_ERP, TijarahOSDemo
from rahbar.erp.tijarah import TijarahERP
from rahbar.erp.tijarah_seed import build


@pytest.fixture(scope="session")
def built_books(tmp_path_factory):
    path = tmp_path_factory.mktemp("books") / "al-majeed.db"
    build(path)
    return path


@pytest.fixture
def make_connect(tmp_path, built_books):
    def connect(slug):
        if slug in FULL_ERP:
            p = tmp_path / f"{slug}-tijarah.db"
            if not p.exists():
                shutil.copy(built_books, p)
            return TijarahERP(slug, p)
        return TijarahOSDemo(slug, tmp_path / f"{slug}.db")
    return connect


@pytest.fixture
def erp(make_connect):
    return make_connect("al-majeed-tyres")
