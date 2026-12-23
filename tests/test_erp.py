"""The ERP itself: double-entry books, stock at average cost, branch positions, and the AI agent's rights."""
import pytest

from rahbar.erp.tijarah import RightsError


@pytest.fixture
def erp(make_connect):
    return make_connect("al-majeed-tyres")


def tb(e):
    return round(e._one("SELECT SUM(debit - credit) AS b FROM postings")["b"], 2)


def test_books_balance_and_stock_is_never_negative(erp):
    assert tb(erp) == 0
    assert not erp._q("SELECT item_id FROM moves GROUP BY item_id, branch_id HAVING SUM(qty) < 0")


def test_position_formula(erp):
    p = erp.position("tyre_track")
    assert p["position"] == pytest.approx(p["receivable"] + p["stock"] + p["cash"] + p["banks"] - p["payable"], abs=2)


def test_cash_sale_moves_stock_cash_and_profit(erp):
    item = next(i for i in erp.items() if i["stock"].get("daniyal", 0) >= 2)
    cash = next(a for a in erp.accounts("daniyal") if a["kind"] == "cash")
    before_q, before_cash = item["stock"]["daniyal"], cash["balance"]
    v = erp.create_voucher("mgr_daniyal", "SL", "daniyal", [{"item_id": item["id"], "qty": 2}],
                           account_id=cash["id"], paid=2 * item["sale_rate"])
    assert v["code"].startswith("SL-") and v["amount"] == 2 * item["sale_rate"]
    assert erp.qty(item["id"], "daniyal") == before_q - 2
    assert next(a for a in erp.accounts("daniyal") if a["id"] == cash["id"])["balance"] == round(before_cash + v["amount"])
    assert tb(erp) == 0


def test_credit_sale_goes_to_receivable(erp):
    cust = erp.parties("amtyres", "customer")[0]
    item = next(i for i in erp.items() if i["stock"].get("amtyres", 0) >= 1)
    before = erp.position("amtyres")["receivable"]
    erp.create_voucher("owner", "SL", "amtyres", [{"item_id": item["id"], "qty": 1}], party_id=cust["id"])
    assert erp.position("amtyres")["receivable"] == pytest.approx(before + item["sale_rate"], abs=1)


@pytest.mark.parametrize("bad,msg", [
    ({"lines": [{"item_id": "T001", "qty": 9999}]}, "only"),
    ({"lines": [{"item_id": "T001", "qty": 1}], "paid": 0}, "walk-in"),
    ({"lines": [{"item_id": "T001", "qty": 0}]}, "at least 1"),
])
def test_invalid_vouchers_are_refused(erp, bad, msg):
    with pytest.raises(ValueError, match=msg):
        erp.create_voucher("owner", "SL", "tyre_track", **bad)


def test_agent_cannot_post_or_change_rates(erp):
    with pytest.raises(RightsError):
        erp.set_rate("T001", 1, user_id="rahbar")
    with pytest.raises(RightsError):
        erp.create_voucher("rahbar", "SL", "tyre_track", [{"item_id": "T001", "qty": 1}])
    assert any(l["action"] == "blocked" for l in erp.userlog(user_id="rahbar"))


def test_agent_requests_need_staff_approval(erp):
    item = next(i for i in erp.items() if i["stock"].get("amt", 0) >= 3)
    before = erp.qty(item["id"], "bin_ibrahim")
    req = erp.request_transfer(item["id"], "amt", "bin_ibrahim", 2, "en")
    assert erp.qty(item["id"], "bin_ibrahim") == before
    tr = erp.approve(req["voucher_id"], "owner")
    assert tr["vtype"] == "TR" and erp.qty(item["id"], "bin_ibrahim") == before + 2
    with pytest.raises(ValueError):
        erp.approve(req["voucher_id"], "owner")
    assert tb(erp) == 0


def test_branch_manager_cannot_change_rates(erp):
    with pytest.raises(RightsError):
        erp.set_rate("T001", 15000, user_id="mgr_tyre_track")


def test_profit_uses_average_cost(erp):
    p = erp.profit(None, "2000-01-01", "2999-12-31")
    assert p["sales"] > 0 and 0 < p["margin"] < 40 and p["net"] == p["gross"] - p["expense_total"]
