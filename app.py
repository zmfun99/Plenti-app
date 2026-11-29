"""Plenti — community food purchasing on Ethereum (simulated).  Run:  streamlit run app.py"""
from pathlib import Path

import streamlit as st

from plenti import views as v
from plenti.engine import demo_pool
from plenti.ui import b64, inject_css

A = Path(__file__).parent / "assets"
st.set_page_config(page_title="Plenti · Purchasing power, shared", page_icon=str(A / "plenti-app-icon.png"),
                   layout="wide", initial_sidebar_state="expanded")
inject_css()
st.logo(str(A / "plenti-logo-reversed.svg"), size="large", icon_image=str(A / "plenti-symbol-reversed.svg"))

if "pool" not in st.session_state:
    st.session_state.pool = demo_pool()
    st.session_state.cart = {}
st.session_state.setdefault("cart", {})

p = st.session_state.pool
ICON = {"offer": "🌱", "funded": "🔒", "delivered": "🚚", "challenge": "⚖️", "settled": "🎉", "expired": "↩️",
        "default": "⛔", "proposal": "🗳️", "info": "•"}

with st.sidebar:
    st.markdown(f"""<div style="font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;color:rgba(247,245,239,.55);margin-top:4px">Pool</div>
      <div style="font-weight:600">{p.name}</div>""", unsafe_allow_html=True)
    st.markdown(f"""<div style="margin:14px 0 8px;padding:14px 16px;border-radius:16px;background:rgba(247,245,239,.06);border:1px solid rgba(247,245,239,.12)">
      <div style="display:flex;justify-content:space-between;align-items:baseline">
        <div><div style="font-size:.68rem;letter-spacing:.14em;text-transform:uppercase;color:rgba(247,245,239,.55)">Simulated clock</div>
        <div style="font-family:'Inter Tight','Inter',sans-serif;font-weight:600;font-size:1.7rem;letter-spacing:-.03em;color:#D4F27A">Day {p.day}</div></div>
        <div style="font-size:.7rem;color:rgba(247,245,239,.6);text-align:right">{len(p.chain.txs):,} txs<br>{len(p.members)} households</div></div>
      <div style="font-size:.72rem;color:rgba(247,245,239,.6);margin-top:4px">Advancing time lets other households order and vote, and enforces deadlines.</div>
      </div>""", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    if c1.button("Next day ⏭", type="primary", width="stretch", key="adv1"):
        p.advance_day()
        v.flash(f"Day {p.day}: households ordered, deadlines checked", "⏩")
        st.rerun()
    if c2.button("+3 days", width="stretch", key="adv3"):
        for _ in range(3):
            p.advance_day()
        v.flash(f"Jumped to day {p.day}", "⏩")
        st.rerun()

pages = {
    "Member": [
        st.Page(v.page_home, title="Home", icon=":material/home:", default=True, url_path="home"),
        st.Page(v.page_market, title="Market", icon=":material/storefront:", url_path="market"),
        st.Page(v.page_orders, title="Your orders", icon=":material/receipt_long:", url_path="orders"),
        st.Page(v.page_wallet, title="Wallet", icon=":material/account_balance_wallet:", url_path="wallet"),
        st.Page(v.page_savings, title="Savings", icon=":material/savings:", url_path="savings"),
        st.Page(v.page_governance, title="Governance", icon=":material/how_to_vote:", url_path="governance"),
    ],
    "Operations": [
        st.Page(v.page_portal, title="Producer portal", icon=":material/agriculture:", url_path="portal"),
        st.Page(v.page_hub, title="Delivery desk", icon=":material/local_shipping:", url_path="delivery"),
        st.Page(v.page_arbiter, title="Arbitration", icon=":material/gavel:", url_path="arbitration"),
    ],
    "Transparency": [
        st.Page(v.page_treasury, title="Treasury & ledger", icon=":material/account_balance:", url_path="treasury"),
        st.Page(v.page_agreements, title="Agreements", icon=":material/description:", url_path="agreements"),
        st.Page(v.page_producers, title="Producers", icon=":material/eco:", url_path="producers"),
        st.Page(v.page_lab, title="Economics lab", icon=":material/science:", url_path="lab"),
    ],
}
nav = st.navigation(pages, position="sidebar", expanded=True)

with st.sidebar:
    cart_n = sum(st.session_state.cart.values())
    if cart_n:
        st.markdown(f"<div style='margin-top:8px;font-size:.8rem;color:#D4F27A'>🧺 {cart_n} item{'s' if cart_n > 1 else ''} in your basket</div>",
                    unsafe_allow_html=True)
    st.markdown("<div style='font-size:.68rem;letter-spacing:.14em;text-transform:uppercase;color:rgba(247,245,239,.5);margin:18px 0 4px'>Live activity</div>",
                unsafe_allow_html=True)
    feed = "".join(f"<div class='pl-feed' style='animation-delay:{i*0.05:.2f}s'><div class='ic'>{ICON.get(n['kind'], '•')}</div>"
                   f"<div><div class='t'>{v.esc(n['text'])}</div><div class='d'>day {n['day']}</div></div></div>"
                   for i, n in enumerate(p.notifications[:7]))
    st.markdown(feed or "<div class='pl-feed'><div class='t'>Quiet so far.</div></div>", unsafe_allow_html=True)
    st.write("")
    if st.button("Reset demo", width="stretch", key="reset"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()
    st.markdown("<div style='font-size:.66rem;color:rgba(247,245,239,.45);margin-top:10px;line-height:1.4'>Concept prototype. Contracts are simulated in Python; "
                "no real money, members or producers. All names are fictional.</div>", unsafe_allow_html=True)

v.show_flash()
nav.run()
