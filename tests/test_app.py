import os, sys
from streamlit.testing.v1 import AppTest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from plenti.engine import Pool, ContractError
H = os.path.join(ROOT, "tests", "page_harness.py")
PAGES = ["page_home","page_market","page_orders","page_wallet","page_savings","page_governance","page_portal",
         "page_hub","page_arbiter","page_treasury","page_agreements","page_producers","page_lab"]

def fresh(page):
    at = AppTest.from_file(H, default_timeout=90); at.session_state["_page"] = page; at.run(); return at

def ok(at, where):
    assert not at.exception, f"{where}: {at.exception}"

def btn(at, key): return at.button(key=key)

def test_all_pages_render():
    for pg in PAGES:
        at = fresh(pg); ok(at, pg)

def test_full_flow():
    at = fresh("page_market"); ok(at, "market")
    p = at.session_state["pool"]
    pot = next(a for a in p.agreements.values() if a.product == "Potatoes")
    at.number_input(key=f"q_{pot.id}").set_value(3).run(); ok(at, "qty")
    btn(at, f"add_{pot.id}").click().run(); ok(at, "add")
    assert at.session_state["cart"][pot.id] == 3
    before = p.balances[Pool.ME]
    btn(at, "commit_basket").click().run(); ok(at, "commit")
    p = at.session_state["pool"]
    assert p.agreements[pot.id].commitments[Pool.ME] >= 3 and p.balances[Pool.ME] < before
    # orders: cancel
    at.session_state["_page"] = "page_orders"; at.run(); ok(at, "orders")
    btn(at, f"cancel_{pot.id}").click().run(); ok(at, "cancel")
    assert Pool.ME not in at.session_state["pool"].agreements[pot.id].commitments
    # wallet top up & withdraw
    at.session_state["_page"] = "page_wallet"; at.run(); ok(at, "wallet")
    b0 = at.session_state["pool"].balances[Pool.ME]
    at.button[0].click().run() if False else None
    sub = [b for b in at.button if "Top up" in b.label][0]; sub.click().run(); ok(at, "topup")
    assert at.session_state["pool"].balances[Pool.ME] > b0
    # delivery desk: sign apples (funded)
    at.session_state["_page"] = "page_hub"; at.run(); ok(at, "hub")
    p = at.session_state["pool"]
    ap = next(a for a in p.agreements.values() if a.state == "Funded")
    at.slider(key=f"acc_{ap.id}").set_value(ap.units_total - 10).run()
    btn(at, f"hub_{ap.id}").click().run(); ok(at, "hub sign")
    btn(at, f"car_{ap.id}").click().run(); ok(at, "carrier sign")
    assert at.session_state["pool"].agreements[ap.id].state == "Delivered"
    # member challenge needs a commitment; challenge as an existing committer through engine then arbitrate via UI
    p = at.session_state["pool"]; m = next(iter(p.agreements[ap.id].commitments))
    p.challenge(m, ap.id, "bruised")
    at.session_state["_page"] = "page_arbiter"; at.run(); ok(at, "arbiter")
    at.radio(key=f"rule_{ap.id}").set_value("Split").run(); ok(at, "radio")
    btn(at, f"res_{ap.id}").click().run(); ok(at, "resolve")
    assert at.session_state["pool"].agreements[ap.id].state == "Settled"
    # governance vote + propose
    at.session_state["_page"] = "page_governance"; at.run(); ok(at, "gov")
    btn(at, "y_1").click().run(); ok(at, "vote")
    assert Pool.ME in at.session_state["pool"].proposals[1].votes
    btn(at, "pp_submit").click().run(); ok(at, "propose")
    assert len(at.session_state["pool"].proposals) == 3
    # producer portal publish
    at.session_state["_page"] = "page_portal"; at.run(); ok(at, "portal")
    n0 = len(at.session_state["pool"].agreements)
    sub = [b for b in at.button if "Publish" in b.label][0]; sub.click().run(); ok(at, "publish")
    assert len(at.session_state["pool"].agreements) == n0 + 1
    # treasury verify + tamper
    at.session_state["_page"] = "page_treasury"; at.run(); ok(at, "treasury")
    btn(at, "verify").click().run(); ok(at, "verify")
    btn(at, "tamper").click().run(); ok(at, "tamper")
    assert any("Tampering detected" in e.value for e in at.error)
    # time passes: settle delivered & expire flows
    p = at.session_state["pool"]
    for _ in range(12): p.advance_day()
    for pg in PAGES:
        at.session_state["_page"] = pg; at.run(); ok(at, pg + " after time")
    assert all(ok_ for _, ok_, _ in at.session_state["pool"].check_invariants())

def test_reverts():
    from plenti.engine import demo_pool
    p = demo_pool()
    a = next(x for x in p.agreements.values() if x.state == "Open")
    for fn in [lambda: p.commit(Pool.ME, a.id, 10_000), lambda: p.withdraw(Pool.ME, 10**9),
               lambda: p.propose(Pool.ME, "x", "set_param", "fee_bps", 900), lambda: p.settle(a.id),
               lambda: p.create_offer("laiterie", "Milk", "🥛", "Dairy", "1 L", 10, 100, 150)]:
        try: fn(); raise AssertionError("should revert")
        except ContractError: pass

if __name__ == "__main__":
    test_reverts(); print("reverts ok")
    test_all_pages_render(); print("pages ok")
    test_full_flow(); print("flow ok")
