"""All Plenti pages. Each page acts on the shared in-memory protocol stored in st.session_state.pool."""
from __future__ import annotations

import copy
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from .engine import (COST_SHARES, FEE_CAP_BPS, ContractError, Pool, addr, eur, net_saving, short)
from .ui import (APRICOT, FOREST, GREEN, INK, LIME, MINT, MUTE, PROD_COLORS, SAND, STONE, b64, badge, bar, card,
                 empty, esc, header, mark, split_bar, stat, steps, style_fig)

ME = Pool.ME


# =============================================================================== helpers

def pool() -> Pool:
    return st.session_state.pool


def flash(msg: str, icon: str = "✅"):
    st.session_state.setdefault("flash", []).append((msg, icon))


def act(fn, ok_msg: str, icon: str = "✅"):
    """Run a contract call. On revert, show the reason; on success, flash a toast and rerun."""
    try:
        fn()
    except ContractError as e:
        st.session_state.setdefault("flash", []).append((f"Reverted — {e}", "⛔"))
        st.rerun()
    else:
        flash(ok_msg, icon)
        st.rerun()


def show_flash():
    for msg, icon in st.session_state.pop("flash", []):
        st.toast(msg, icon=icon)


def my_committed(p: Pool) -> int:
    return sum(a.commitments.get(ME, 0) * a.gross_price for a in p.agreements.values()
               if a.state in ("Open", "Funded", "Delivered", "Challenged"))


def my_savings(p: Pool):
    recs = p.member_spend.get(ME, {})
    paid = sum(r["paid"] for r in recs.values())
    retail = sum(r["retail"] for r in recs.values())
    return paid, retail


def days_left(p: Pool, d: int) -> str:
    n = d - p.day
    if n < 0:
        return "closed"
    return "today" if n == 0 else f"{n} day{'s' if n > 1 else ''}"


def producer_name(p: Pool, key: str) -> str:
    return p.producers[key].name


def saving_pct(a) -> float:
    return 1 - a.gross_price / a.retail_ref if a.retail_ref else 0


# =============================================================================== HOME

def page_home():
    p = pool()
    t = p.totals()
    power = t["free"] + t["escrow"]
    open_lots = sum(1 for a in p.agreements.values() if a.state == "Open")
    cover = b64("cover-abundance.svg")
    hero = f"""
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Inter+Tight:wght@600&display=swap" rel="stylesheet">
    <style>
      body{{margin:0;font-family:Inter,sans-serif}}
      .h{{position:relative;height:290px;border-radius:26px;overflow:hidden;color:#F7F5EF;
         background:radial-gradient(120% 120% at 85% 20%,#17573F 0%,#0F3B2C 45%,#0A261D 100%);}}
      .art{{position:absolute;right:-70px;top:-40px;width:400px;opacity:.95;animation:spin 90s linear infinite, in 1.2s cubic-bezier(.2,.7,.2,1) both}}
      @keyframes spin{{to{{transform:rotate(360deg)}}}}
      @keyframes in{{from{{opacity:0;transform:scale(.85) rotate(-20deg)}}}}
      @keyframes up{{from{{opacity:0;transform:translateY(16px)}}}}
      .c{{position:absolute;left:36px;top:30px;right:360px;animation:up .7s both}}
      .k{{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:#D4F27A;font-weight:600}}
      .t{{font-family:'Inter Tight',Inter;font-weight:600;font-size:40px;letter-spacing:-.04em;line-height:1.02;margin-top:10px}}
      .t span{{color:#D4F27A}}
      .row{{position:absolute;left:36px;bottom:28px;display:flex;gap:44px}}
      .s{{animation:up .7s both}} .s:nth-child(2){{animation-delay:.12s}} .s:nth-child(3){{animation-delay:.24s}}
      .v{{font-family:'Inter Tight',Inter;font-weight:600;font-size:34px;letter-spacing:-.04em}}
      .l{{font-size:12px;color:rgba(247,245,239,.7);margin-top:2px}}
      .live{{display:inline-flex;align-items:center;gap:7px;font-size:12px;color:rgba(247,245,239,.8);margin-top:14px}}
      .live i{{width:8px;height:8px;border-radius:50%;background:#D4F27A;animation:p 1.6s infinite}}
      @keyframes p{{0%{{box-shadow:0 0 0 0 rgba(212,242,122,.6)}}70%{{box-shadow:0 0 0 9px rgba(212,242,122,0)}}100%{{box-shadow:0 0 0 0 rgba(212,242,122,0)}}}}
    </style>
    <div class="h">
      <img class="art" src="data:image/svg+xml;base64,{cover}">
      <div class="c"><div class="k">{esc(p.name)} pool · day {p.day}</div>
        <div class="t">Bonjour, Inès.<br><span>Your neighbourhood buys together.</span></div>
        <div class="live"><i></i>Contracts live on Base (simulated) · {len(p.chain.txs):,} transactions</div></div>
      <div class="row">
        <div class="s"><div class="v" data-n="{power/100:.0f}" data-p="€">€0</div><div class="l">Pool purchasing power</div></div>
        <div class="s"><div class="v" data-n="{t['members']}">0</div><div class="l">Households</div></div>
        <div class="s"><div class="v" data-n="{open_lots}">0</div><div class="l">Lots open now</div></div>
      </div>
    </div>
    <script>
      document.querySelectorAll('.v').forEach(el=>{{
        const n=+el.dataset.n, p=el.dataset.p||'', t0=performance.now(), d=1400;
        const f=t=>{{const k=Math.min(1,(t-t0)/d), e=1-Math.pow(1-k,3);
          el.textContent=p+Math.round(n*e).toLocaleString('en-US'); if(k<1) requestAnimationFrame(f);}};
        requestAnimationFrame(f);}});
    </script>"""
    if hasattr(st, "iframe"):
        st.iframe(hero.strip(), height=296)
    else:  # older Streamlit
        components.html(hero, height=296)

    free = p.balances[ME]
    committed = my_committed(p)
    paid, retail = my_savings(p)
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        card(f"""<div class="pl-kicker">Your budget</div>
        <div class="pl-row" style="margin-top:10px">{stat(eur(free), 'Available — withdraw anytime')}{stat(eur(committed), 'Committed in lots', GREEN)}</div>
        <div style="margin-top:14px">{bar(committed / max(1, free + committed))}</div>""", delay=1)
    with c2:
        pct = (1 - paid / retail) * 100 if retail else 0
        card(f"""<div class="pl-kicker">Your savings so far</div>
        <div style="margin-top:10px">{stat(f'{pct:.1f}%', f'Paid {eur(paid)} for groceries worth {eur(retail)} at retail', GREEN)}</div>""", delay=2)
    with c3:
        card(f"""<div class="pl-kicker">Next pick-up</div>
        <div style="margin-top:10px">{stat('Thu 18:00', 'Saint-Sever collection point · bring your QR code', INK)}</div>""",
             cls="sand", delay=3)

    st.write("")
    st.markdown("#### Closing soon")
    lots = sorted([a for a in p.agreements.values() if a.state == "Open"], key=lambda a: (a.funding_deadline, -a.progress))[:3]
    if not lots:
        empty("🧺", "No open lots right now — advance the day or ask a producer to post an offer.")
    cols = st.columns(3, gap="medium")
    for i, a in enumerate(lots):
        with cols[i]:
            product_card(p, a, delay=i)
            if st.button(f"Add 1 × {a.unit_label}", key=f"home_add_{a.id}", width="stretch"):
                st.session_state.cart[a.id] = st.session_state.cart.get(a.id, 0) + 1
                flash(f"{a.emoji} {a.product} added to your basket", "🧺")
                st.rerun()

    st.write("")
    st.markdown("#### Why your money is safe here")
    c1, c2, c3 = st.columns(3, gap="medium")
    items = [("🔒", "Held by rules, not by Plenti", "Your budget sits in the PoolVault contract. It can only pay approved producers, within limits members voted on."),
             ("⏳", "Paid only on delivery", "Each lot is its own contract. Producers are paid after the hub and carrier sign for the delivery and a 48-hour window closes."),
             ("↩️", "Refunds are automatic", "If a lot is not funded, not delivered or partly rejected, the contract sends your share back — nobody has to approve it.")]
    for col, (e, t_, d) in zip((c1, c2, c3), items):
        with col:
            card(f'<div style="font-size:26px">{e}</div><h4 style="margin:8px 0 4px">{t_}</h4><div class="pl-muted pl-small">{d}</div>')


def product_card(p: Pool, a, delay: int = 0, show_deadline: bool = True):
    bg1, bg2 = PROD_COLORS.get(a.category, ("#F1F1F1", "#E5E5E5"))
    sv = saving_pct(a) * 100
    pr = p.producers[a.producer_key]
    left = a.units_total - a.units_committed
    st.markdown(f"""
    <div class="pl-prod d{delay}">
      <div class="blob" style="background:radial-gradient(circle at 30% 25%,{bg1},{bg2})">
        <span>{a.emoji}</span>{f'<div class="pl-save">−{sv:.0f}% vs retail</div>' if sv > 0 else ''}</div>
      <div class="name">{esc(a.product)}</div>
      <div class="meta">{esc(pr.name)} · {esc(pr.place)} · {esc(a.unit_label)}</div>
      <div class="pl-row" style="margin-top:10px">
        <div><span class="price">{eur(a.gross_price)}</span><span class="ref">{eur(a.retail_ref)}</span></div>
        {badge(a.state)}</div>
      <div style="margin-top:10px">{bar(a.progress)}</div>
      <div class="pl-row pl-tiny pl-muted" style="margin-top:6px">
        <span>{a.units_committed}/{a.units_total} committed · {left} left</span>
        {f'<span>closes in {days_left(p, a.funding_deadline)}</span>' if show_deadline and a.state == 'Open' else ''}</div>
    </div>""", unsafe_allow_html=True)


# =============================================================================== MARKET

def page_market():
    p = pool()
    header("Market", "This week's lots", "Every product is a purchase agreement with a producer. Your order reserves money in that lot's contract; you pay only for what is delivered and accepted.")
    open_lots = [a for a in p.agreements.values() if a.state == "Open"]
    left, right = st.columns([2.35, 1], gap="large")
    with left:
        f1, f2 = st.columns([2, 1])
        with f1:
            cat = st.pills("Category", ["All", "Vegetables", "Fruit", "Staples", "Dairy"], default="All",
                           key="mk_cat", label_visibility="collapsed")
        with f2:
            sort = st.selectbox("Sort", ["Closing soonest", "Biggest saving", "Nearly funded"], key="mk_sort",
                                label_visibility="collapsed")
        lots = [a for a in open_lots if cat in (None, "All") or a.category == cat]
        key = {"Closing soonest": lambda a: (a.funding_deadline, a.id), "Biggest saving": lambda a: -saving_pct(a),
               "Nearly funded": lambda a: -a.progress}[sort]
        lots.sort(key=key)
        if not lots:
            empty("🌱", "Nothing open in this category. Producers post new lots every few days.")
        for row in range(0, len(lots), 2):
            cols = st.columns(2, gap="medium")
            for j, a in enumerate(lots[row:row + 2]):
                with cols[j]:
                    product_card(p, a, delay=j)
                    remaining = a.units_total - a.units_committed - st.session_state.cart.get(a.id, 0)
                    q1, q2 = st.columns([1, 1.4])
                    with q1:
                        qty = st.number_input("Qty", 1, max(1, remaining), 1, key=f"q_{a.id}", label_visibility="collapsed",
                                              disabled=remaining <= 0)
                    with q2:
                        if st.button("Add to basket", key=f"add_{a.id}", type="primary", width="stretch", disabled=remaining <= 0):
                            st.session_state.cart[a.id] = st.session_state.cart.get(a.id, 0) + int(qty)
                            flash(f"{qty} × {a.product} added", "🧺")
                            st.rerun()
                    st.write("")
    with right:
        basket_panel(p)


def basket_panel(p: Pool):
    cart = {k: v for k, v in st.session_state.cart.items() if k in p.agreements and p.agreements[k].state == "Open" and v > 0}
    st.session_state.cart = cart
    total = sum(p.agreements[k].gross_price * v for k, v in cart.items())
    retail = sum(p.agreements[k].retail_ref * v for k, v in cart.items())
    producer = sum(p.agreements[k].producer_price * v for k, v in cart.items())
    with st.container(border=True):
        st.markdown(f'<div class="pl-kicker pl-basket">Your basket</div><div class="pl-title" style="font-size:1.7rem">{eur(total)}</div>'
                    f'<div class="pl-muted pl-small">Available: {eur(p.balances[ME])}</div>', unsafe_allow_html=True)
        if not cart:
            st.markdown('<div class="pl-muted pl-small" style="padding:18px 0">Your basket is empty. Add lots from the market — nothing is charged until you commit.</div>', unsafe_allow_html=True)
            return
        for aid, u in cart.items():
            a = p.agreements[aid]
            c1, c2 = st.columns([3, 1])
            c1.markdown(f"**{a.emoji} {a.product}**  \n<span class='pl-muted pl-tiny'>{u} × {a.unit_label} · {eur(a.gross_price * u)}</span>",
                        unsafe_allow_html=True)
            if c2.button("✕", key=f"rm_{aid}", help="Remove"):
                st.session_state.cart.pop(aid)
                st.rerun()
        other = total - producer
        fee = total * p.params["fee_bps"] // 10_000
        reserve = total * p.params["reserve_bps"] // 10_000
        ops = other - fee - reserve
        st.markdown("<div class='pl-small' style='margin:6px 0 2px;font-weight:600'>Where it goes</div>" +
                    split_bar([("Producers", producer, GREEN), ("Logistics & handling", ops, MINT),
                               ("Plenti fee", fee, APRICOT), ("Reserve", reserve, FOREST)]), unsafe_allow_html=True)
        if retail:
            st.markdown(f"<div style='margin-top:12px' class='pl-small'>Same basket at retail: <b>{eur(retail)}</b> · "
                        f"you save <b style='color:{GREEN}'>{eur(retail - total)}</b></div>", unsafe_allow_html=True)
        enough = total <= p.balances[ME]
        if not enough:
            st.warning(f"Top up {eur(total - p.balances[ME])} in Wallet to commit this basket.")
        if st.button(f"Commit {eur(total)}", type="primary", width="stretch", disabled=not enough, key="commit_basket"):
            def go_():
                for aid, u in list(cart.items()):
                    p.commit(ME, aid, u)
                st.session_state.cart = {}
            act(go_, f"Committed {eur(total)} into {len(cart)} purchase agreement{'s' if len(cart) > 1 else ''}", "🔒")
        st.markdown("<div class='pl-tiny pl-muted' style='margin-top:8px'>Funds move from the PoolVault into each lot's contract. "
                    "Cancel anytime while a lot is still open.</div>", unsafe_allow_html=True)


# =============================================================================== MY ORDERS

def page_orders():
    p = pool()
    header("Your orders", "Follow every euro", "Each order lives inside a lot's purchase agreement. Watch it move from open to settled — or come back automatically.")
    mine = [a for a in p.agreements.values() if ME in a.commitments]
    if not mine:
        empty("🧾", "No orders yet. Your first basket is one click away in the Market.")
        return
    order = {"Challenged": 0, "Delivered": 1, "Funded": 2, "Open": 3, "Settled": 4, "Expired": 5, "Defaulted": 6}
    for a in sorted(mine, key=lambda a: (order[a.state], -a.id)):
        u = a.commitments[ME]
        with st.container(border=True):
            c1, c2, c3 = st.columns([1.3, 2.2, 1.2], vertical_alignment="center")
            with c1:
                st.markdown(f"<div style='font-size:34px'>{a.emoji}</div><div style='font-weight:600;font-size:1.05rem'>{a.product}</div>"
                            f"<div class='pl-muted pl-tiny'>{u} × {a.unit_label} · {producer_name(p, a.producer_key)}</div>"
                            f"<div style='margin-top:6px'>{badge(a.state)}</div>", unsafe_allow_html=True)
            with c2:
                st.markdown(steps(a), unsafe_allow_html=True)
                st.markdown(f"<div class='pl-tiny pl-muted'>{order_status_text(p, a)}</div>", unsafe_allow_html=True)
            with c3:
                st.markdown(stat(eur(u * a.gross_price), "reserved in contract" if a.state not in ("Settled", "Expired", "Defaulted") else "your order"),
                            unsafe_allow_html=True)
                if a.state == "Open":
                    if st.button("Cancel order", key=f"cancel_{a.id}", width="stretch"):
                        act(lambda: p.cancel_commitment(ME, a.id), f"{a.product} cancelled — {eur(u * a.gross_price)} back in your balance", "↩️")
                if a.state == "Delivered":
                    with st.popover("Report a problem", width="stretch"):
                        reason = st.text_area("What went wrong?", key=f"why_{a.id}", placeholder="e.g. half the apples in my bag were bruised")
                        st.caption(f"Window closes after day {a.challenge_end}. Funds freeze until the arbitration panel rules.")
                        if st.button("Open challenge", key=f"ch_{a.id}", type="primary"):
                            act(lambda: p.challenge(ME, a.id, reason), "Challenge filed — lot funds frozen for arbitration", "⚖️")
            if a.settlement:
                s = a.settlement
                st.markdown("<div class='pl-tiny pl-muted' style='margin-bottom:6px'>How this lot's escrow was settled</div>" +
                            split_bar([("Producer", s["producer"], GREEN), ("Logistics", s["ops"], MINT), ("Fee", s["fee"], APRICOT),
                                       ("Reserve", s["reserve"], FOREST), ("Refunded", s["refunds"], STONE)]), unsafe_allow_html=True)


def split_note(r: dict) -> str:
    return f" ({r['split_bps'] / 100:.0f}% to producer)" if r["outcome"] == "Split" else ""


def order_status_text(p: Pool, a) -> str:
    s = a.state
    if s == "Open":
        return (f"Collecting orders · {a.units_committed}/{a.units_total} · threshold closes in {days_left(p, a.funding_deadline)}. "
                "If it isn't met, you are refunded automatically.")
    if s == "Funded":
        return f"Fully funded — money locked for {producer_name(p, a.producer_key)}. Delivery due by day {a.delivery_deadline}."
    if s == "Delivered":
        return f"Delivered: {a.accepted_units}/{a.units_total} accepted. Challenge window open until day {a.challenge_end}."
    if s == "Challenged":
        return "Disputed — funds frozen. The arbitration panel can only release, refund, or split."
    if s == "Settled":
        return f"Settled on day {a.settlement['day']}. Producer paid for accepted units; any remainder refunded to member balances."
    if s == "Expired":
        return "Funding threshold missed — every commitment was refunded automatically."
    return "Producer did not deliver in time — full refund, producer bond slashed to the reserve."


def short_status(p: Pool, a) -> str:
    s = a.state
    if s == "Open":
        return f"{a.units_committed}/{a.units_total} committed · closes in {days_left(p, a.funding_deadline)}"
    if s == "Funded":
        return f"Funded · deliver by day {a.delivery_deadline}"
    if s == "Delivered":
        return f"{a.accepted_units}/{a.units_total} accepted · window to day {a.challenge_end}"
    if s == "Challenged":
        return "In arbitration"
    if s == "Settled":
        return f"Paid {eur(a.settlement['producer'])} on day {a.settlement['day']}"
    return s


# =============================================================================== WALLET

def page_wallet():
    p = pool()
    header("Wallet", "Euros in, euros out", "You only ever see euros. Behind the scenes a licensed partner converts them to EURC, a regulated euro stablecoin, held in your smart account.")
    me = p.member_addr(ME)
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        card(f'<div class="pl-kicker">Available</div>{stat(eur(p.balances[ME]), "Unreserved — yours to spend or withdraw")}', cls="forest", delay=1)
    with c2:
        card(f'<div class="pl-kicker">Committed</div>{stat(eur(my_committed(p)), "Locked in purchase agreements")}', delay=2)
    with c3:
        card(f'<div class="pl-kicker">Smart account</div><div style="margin:10px 0 4px"><span class="pl-hash">{short(me)}</span></div>'
             f'<div class="pl-muted pl-tiny">ERC-4337 · passkey secured · gas sponsored · exportable to self-custody</div>', delay=3)
    st.write("")
    t1, t2, t3 = st.tabs(["Top up", "Withdraw", "Activity"])
    with t1:
        with st.form("topup"):
            a1, a2 = st.columns(2)
            amt = a1.number_input("Amount (€)", 5.0, 2000.0, float(p.params["contribution"] / 100), 5.0)
            method = a2.selectbox("Pay with", ["SEPA transfer", "Card", "Apple Pay"])
            st.caption("The licensed ramp partner verifies identity once; only a yes/no membership flag goes on-chain.")
            if st.form_submit_button(f"Top up", type="primary"):
                act(lambda: p.deposit(ME, int(round(amt * 100)), method), f"€{amt:,.2f} added to your Plenti balance", "💶")
    with t2:
        with st.form("withdraw"):
            mx = p.balances[ME] / 100
            if mx <= 0:
                st.info("Nothing to withdraw — your whole balance is committed in lots.")
            amt = st.number_input("Amount (€)", 0.0, max(0.0, mx), min(mx, 20.0), 1.0, disabled=mx <= 0)
            st.caption("Only unreserved money can leave. Committed money waits for its lot to settle or refund.")
            if st.form_submit_button("Withdraw to bank", disabled=mx <= 0):
                act(lambda: p.withdraw(ME, int(round(amt * 100))), f"€{amt:,.2f} on its way to your bank", "🏦")
    with t3:
        tag = "member " + me[:8]
        rows = [t for t in p.chain.txs if me in (t.frm, t.to) or tag in t.memo][::-1][:60]
        ledger_table(rows, key="wallet_ledger", height=360)


# =============================================================================== AGREEMENTS EXPLORER

def page_agreements():
    p = pool()
    header("Agreements", "Every lot, every contract", "Each purchase agreement is an independent contract holding only its own money. Open one to see its terms, attestations and settlement.")
    states = ["All", "Open", "Funded", "Delivered", "Challenged", "Settled", "Expired", "Defaulted"]
    sel = st.segmented_control("State", states, default="All", key="ag_state", label_visibility="collapsed")
    lots = [a for a in p.agreements.values() if sel in (None, "All") or a.state == sel]
    counts = {s: sum(1 for a in p.agreements.values() if a.state == s) for s in states[1:]}
    st.caption(" · ".join(f"{s}: {n}" for s, n in counts.items() if n))
    if not lots:
        empty("🔍", "No agreements in this state.")
    for a in sorted(lots, key=lambda a: -a.id):
        pr = p.producers[a.producer_key]
        title = f"{a.emoji}  #{a.id} · {a.product} — {pr.name}  ·  {a.state}  ·  {eur(a.escrow)} in escrow"
        with st.expander(title, expanded=False):
            c1, c2 = st.columns([1.4, 1], gap="large")
            with c1:
                st.markdown(steps(a), unsafe_allow_html=True)
                st.markdown(f"<div class='pl-small' style='margin-top:6px'>{order_status_text(p, a)}</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='margin-top:12px'>{bar(a.progress)}</div>"
                            f"<div class='pl-tiny pl-muted' style='margin-top:4px'>{a.units_committed}/{a.units_total} units · "
                            f"{len(a.commitments)} households</div>", unsafe_allow_html=True)
                atts = [x for x in p.attestations if x.agreement_id == a.id]
                if atts:
                    st.markdown("**Attestations**")
                    for x in atts:
                        st.markdown(f"<div class='pl-small'>✍️ <b>{x.role}</b> · {esc(x.signer)} · day {x.day} · "
                                    f"<span class='pl-hash'>{x.uid[:14]}…</span></div>", unsafe_allow_html=True)
                if a.challenge_reason:
                    st.markdown(f"<div class='pl-small' style='margin-top:8px'>⚖️ Challenge: “{esc(a.challenge_reason)}”</div>", unsafe_allow_html=True)
                if a.ruling:
                    r = a.ruling
                    st.markdown(f"<div class='pl-small'>Ruling: <b>{r['outcome']}</b>"
                                f"{split_note(r)}"
                                f" — {esc(r['reason'] or 'no written reason')}</div>", unsafe_allow_html=True)
            with c2:
                terms = pd.DataFrame([
                    ("Contract", short(a.address)), ("Producer price / unit", eur(a.producer_price)),
                    ("Member price / unit", eur(a.gross_price)), ("Retail benchmark / unit", eur(a.retail_ref)),
                    ("Fee (locked at creation)", f"{a.fee_bps/100:.1f}%"), ("Supplier bond", eur(a.bond)),
                    ("Funding deadline", f"day {a.funding_deadline}"), ("Delivery deadline", f"day {a.delivery_deadline}"),
                    ("Evidence hash", (a.evidence_hash or "—")[:18] + ("…" if a.evidence_hash else "")),
                ], columns=["Term", "Value"])
                st.dataframe(terms, hide_index=True, width="stretch")
                if a.settlement:
                    s = a.settlement
                    st.markdown(split_bar([("Producer", s["producer"], GREEN), ("Logistics", s["ops"], MINT), ("Fee", s["fee"], APRICOT),
                                           ("Reserve", s["reserve"], FOREST), ("Refunds", s["refunds"], STONE)]), unsafe_allow_html=True)
                if a.state in ("Open", "Funded") and (
                        (a.state == "Open" and p.day > a.funding_deadline) or (a.state == "Funded" and p.day > a.delivery_deadline)):
                    if st.button("Trigger expiry", key=f"exp_{a.id}"):
                        act(lambda: p.expire_or_default(a.id), "Deadline enforced — refunds sent", "↩️")


# =============================================================================== TREASURY

def ledger_table(rows, key: str, height: int = 420):
    if not rows:
        empty("📜", "No transactions yet.")
        return
    df = pd.DataFrame([{"#": t.idx, "Day": t.day, "Type": t.kind, "From": short(t.frm), "To": short(t.to),
                        "Amount": eur(t.amount) if t.amount else "", "Memo": t.memo, "Tx hash": t.hash[:18] + "…"} for t in rows])
    st.dataframe(df, hide_index=True, width="stretch", height=height, key=key,
                 column_config={
                                "#": st.column_config.NumberColumn(width="small"), "Day": st.column_config.NumberColumn(width="small")})


def page_treasury():
    p = pool()
    t = p.totals()
    header("Treasury", "Books anyone can open", "These figures are read straight from the contracts. Members, producers and auditors see the same ledger — no report from Plenti needed.")
    c = st.columns(5, gap="small")
    vals = [("Free in vault", t["free"], INK), ("In escrow", t["escrow"], GREEN), ("Paid to producers", t["producers"], GREEN),
            ("Plenti fees", t["fee"], APRICOT), ("Co-op reserve", t["reserve"], FOREST)]
    for i, (k, v, col) in enumerate(vals):
        with c[i]:
            card(stat(eur(v, False), k, col), delay=i % 5)
    st.write("")
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        st.markdown("#### Where committed money went")
        settled = [a for a in p.agreements.values() if a.settlement]
        outs = [("Producers", sum(a.settlement["producer"] for a in settled), GREEN),
                ("Logistics & hub", sum(a.settlement["ops"] for a in settled), MINT),
                ("Plenti fee", sum(a.settlement["fee"] for a in settled), APRICOT),
                ("Co-op reserve", sum(a.settlement["reserve"] for a in settled), FOREST),
                ("Refunded", sum(tx.amount for tx in p.chain.txs if tx.kind == "Refund"), STONE),
                ("Still in escrow", t["escrow"], "#7FB89A")]
        outs = [o for o in outs if o[1] > 0]
        total_in = sum(v for _, v, _ in outs)
        outs.sort(key=lambda o: o[1])
        fig = go.Figure(go.Bar(
            x=[v / 100 for _, v, _ in outs], y=[n for n, _, _ in outs], orientation="h",
            marker=dict(color=[c for *_, c in outs], cornerradius=8),
            text=[f"{eur(v, False)} · {v / total_in * 100:.0f}%" for _, v, _ in outs], textposition="outside",
            cliponaxis=False, hovertemplate="%{y}: €%{x:,.2f}<extra></extra>"))
        fig.update_xaxes(visible=False, range=[0, max(v for _, v, _ in outs) / 100 * 1.32])
        fig.update_yaxes(showgrid=False)
        st.markdown(f"<div class='pl-muted pl-small'>{eur(total_in, False)} committed to purchase agreements so far</div>", unsafe_allow_html=True)
        st.plotly_chart(style_fig(fig, 330, bargap=.35), key="flows")
        st.caption("Settled lots split money between producer, logistics, fee and reserve; failed or partial lots flow back as refunds.")
    with right:
        st.markdown("#### Verify it yourself")
        st.markdown("<div class='pl-muted pl-small'>Recompute every transaction hash and check that no money was created or lost.</div>",
                    unsafe_allow_html=True)
        if st.button("Run verification", type="primary", key="verify", width="stretch"):
            st.session_state.verified = p.day, len(p.chain.txs)
        if st.session_state.get("verified"):
            html_ = "".join(
                f'<div class="pl-check" style="animation-delay:{i*0.12:.2f}s"><div class="ok {"y" if ok else "n"}" style="animation-delay:{i*0.12:.2f}s">{"✓" if ok else "✕"}</div>'
                f'<div><div class="pl-small" style="font-weight:600">{esc(n)}</div><div class="pl-tiny pl-muted">{esc(d)}</div></div></div>'
                for i, (n, ok, d) in enumerate(p.check_invariants()))
            st.markdown(html_, unsafe_allow_html=True)
        with st.expander("🧪 What if someone edits the books?"):
            st.markdown("<div class='pl-small'>Pick a past transaction and secretly change its amount in a <b>copy</b> of the ledger. "
                        "Verification will point at the exact tampered entry.</div>", unsafe_allow_html=True)
            money_txs = [tx for tx in p.chain.txs if tx.amount]
            idx = st.selectbox("Transaction", [tx.idx for tx in money_txs][-40:], format_func=lambda i: f"#{i} {p.chain.txs[i].kind} {eur(p.chain.txs[i].amount)}",
                               key="tamper_idx")
            if st.button("Tamper with a copy", key="tamper"):
                ch = copy.deepcopy(p.chain)
                ch.txs[idx].amount += 10_000
                ok, at = ch.verify()
                if not ok:
                    st.error(f"Tampering detected at transaction #{at}: its hash no longer matches its contents, and every later block breaks with it.")
    st.markdown("#### Ledger")
    q1, q2 = st.columns([2, 1])
    search = q1.text_input("Search memo, type or hash", key="ledger_q", placeholder="e.g. Refund, #5, 0x3f…", label_visibility="collapsed")
    kinds = sorted({tx.kind for tx in p.chain.txs if tx.kind != "Block"})
    kind = q2.multiselect("Types", kinds, key="ledger_k", placeholder="All types", label_visibility="collapsed")
    rows = [tx for tx in p.chain.txs if tx.kind != "Block"]
    if kind:
        rows = [tx for tx in rows if tx.kind in kind]
    if search:
        s = search.lower()
        rows = [tx for tx in rows if s in tx.memo.lower() or s in tx.kind.lower() or s in tx.hash]
    ledger_table(rows[::-1][:500], key="ledger_main", height=420)
    st.caption(f"Showing {min(len(rows), 500)} of {len(rows)} transactions. Personal data never appears — members are pseudonymous addresses.")


# =============================================================================== PRODUCERS (public)

def page_producers():
    p = pool()
    header("Producers", "The people behind the food", "Track records are built from signed delivery attestations — no platform can edit them.")
    cols = st.columns(3, gap="medium")
    for i, pr in enumerate(p.producers.values()):
        lots = [a for a in p.agreements.values() if a.producer_key == pr.key]
        settled = [a for a in lots if a.state == "Settled"]
        acc = sum(a.accepted_units or 0 for a in settled) / max(1, sum(a.units_total for a in settled)) if settled else None
        reserved = sum(a.escrow for a in lots if a.state in ("Funded", "Delivered", "Challenged"))
        with cols[i % 3]:
            st.markdown(f"""<div class="pl-card d{i%3}" style="padding:0;overflow:hidden">
              <div style="height:84px;background:linear-gradient(135deg,{pr.color},{pr.color}99);display:flex;align-items:flex-end;padding:12px 18px">
                <div style="width:52px;height:52px;border-radius:16px;background:#fff;display:flex;align-items:center;justify-content:center;font-size:24px;
                  box-shadow:0 6px 14px rgba(0,0,0,.12);transform:translateY(26px)">{PROD_EMOJI.get(pr.key, '🌾')}</div></div>
              <div style="padding:34px 18px 18px">
                <div class="pl-row"><div style="font-weight:600;font-size:1.08rem">{esc(pr.name)}</div>
                  {'<span class="pl-badge st-Settled">Approved</span>' if pr.approved else '<span class="pl-badge st-Queued">Awaiting vote</span>'}</div>
                <div class="pl-muted pl-tiny">{esc(pr.farm)} · {esc(pr.place)} · {pr.hectares} ha · since {pr.since}</div>
                <div class="pl-small" style="margin-top:10px;min-height:58px">{esc(pr.bio)}</div>
                <div class="pl-row" style="margin-top:12px">
                  {stat(eur(p.producer_paid.get(pr.key, 0), False), 'paid by the pool')}
                  {stat(f'{acc*100:.0f}%' if acc is not None else '—', 'accepted at delivery')}</div>
                <div class="pl-tiny pl-muted" style="margin-top:10px">{len(settled)} settled · {eur(reserved, False)} reserved now · <span class="pl-hash">{short(pr.address)}</span></div>
              </div></div>""", unsafe_allow_html=True)
            st.write("")


# =============================================================================== PRODUCER PORTAL

PROD_EMOJI = {"thomas": "🍅", "hetres": "🥔", "verger": "🍎", "plaine": "🌾", "laiterie": "🥛"}
EMOJI = {"Vegetables": ["🥕", "🥔", "🍅", "🥬", "🧅", "🥒", "🎃", "🫑"], "Fruit": ["🍎", "🍐", "🍓", "🍇", "🍒", "🍑"],
         "Staples": ["🌾", "🫘", "🥚", "🍞", "🍯"], "Dairy": ["🥛", "🧈", "🧀", "🍶"]}


def page_portal():
    p = pool()
    header("Producer portal", "Funds you can see before you harvest", "Post an offer, watch it fill, and see the money locked in the contract before you pick a single crate.")
    keys = list(p.producers)
    who = st.selectbox("Signed in as", keys, format_func=lambda k: f"{p.producers[k].name} — {p.producers[k].place}", key="portal_who")
    pr = p.producers[who]
    lots = [a for a in p.agreements.values() if a.producer_key == who]
    reserved = sum(a.escrow for a in lots if a.state in ("Funded", "Delivered", "Challenged"))
    pending = sum(a.escrow for a in lots if a.state == "Open")
    c = st.columns(3, gap="medium")
    with c[0]:
        card(f'<div class="pl-kicker">Locked for you</div>{stat(eur(reserved), "In funded contracts — verifiable on-chain")}', cls="forest", delay=1)
    with c[1]:
        card(f'<div class="pl-kicker">Still collecting</div>{stat(eur(pending), "Committed to your open lots")}', delay=2)
    with c[2]:
        card(f'<div class="pl-kicker">Paid to date</div>{stat(eur(p.producer_paid.get(who, 0)), "Usually within days of delivery")}', delay=3)
    st.write("")
    left, right = st.columns([1, 1.15], gap="large")
    with left:
        st.markdown("#### Post a new offer")
        if not pr.approved:
            st.warning(f"{pr.name} is not yet on the pool's approved list. Members must vote first — see Governance.")
        cat = st.selectbox("Category", list(EMOJI), key="of_cat")
        with st.form("offer", border=True):
            f1, f2 = st.columns([1, 2])
            emoji = f1.selectbox("Icon", EMOJI[cat])
            name = f2.text_input("Product", "Carrots" if cat == "Vegetables" else "")
            f3, f4 = st.columns(2)
            unit = f3.text_input("Unit", "2 kg bag")
            units = f4.number_input("Units in lot", 10, 5000, 300, 10)
            f5, f6 = st.columns(2)
            price = f5.number_input("Your price per unit (€)", 0.10, 100.0, 2.40, 0.10)
            ref = f6.number_input("Typical retail per unit (€)", 0.10, 200.0, 4.20, 0.10)
            f7, f8 = st.columns(2)
            fdays = f7.slider("Funding window (days)", 1, 10, 4)
            ddays = f8.slider("Delivery by (days)", fdays + 1, 21, max(fdays + 4, 8))
            gross = p.gross_unit_price(int(round(price * 100)))
            lot_val = int(round(price * 100)) * (1 + p.params["premium_bps"] / 10_000) * units
            st.markdown(f"<div class='pl-small'>Members will pay <b>{eur(gross)}</b> per unit (your price + logistics, fee and reserve) · "
                        f"lot value <b>{eur(int(lot_val))}</b> of max {eur(p.params['lot_cap'], False)} · bond {eur(max(2000, int(lot_val)//50))}"
                        f"{' · ⚠️ members pay more than retail' if gross > ref * 100 else ''}</div>", unsafe_allow_html=True)
            if st.form_submit_button("Publish offer", type="primary", disabled=not pr.approved):
                if not name.strip():
                    flash("Give the product a name", "⚠️")
                    st.rerun()
                act(lambda: p.create_offer(who, name.strip(), emoji, cat, unit, int(units), int(round(price * 100)),
                                           int(round(ref * 100)), fdays, ddays), f"{emoji} {name} is live in the market", "🌱")
    with right:
        st.markdown("#### Your lots")
        if not lots:
            empty("🧺", "No lots yet.")
        for a in sorted(lots, key=lambda a: -a.id):
            with st.container(border=True):
                st.markdown(f"<div class='pl-row'><div><b>{a.emoji} {a.product}</b> <span class='pl-muted pl-tiny'>#{a.id} · {a.units_total} × {a.unit_label}</span></div>{badge(a.state)}</div>"
                            f"<div style='margin:8px 0 4px'>{bar(a.progress)}</div>"
                            f"<div class='pl-row pl-tiny pl-muted'><span>{eur(a.escrow)} in contract</span><span>{short_status(p, a)}</span></div>",
                            unsafe_allow_html=True)


# =============================================================================== HUB & CARRIER

def page_hub():
    p = pool()
    header("Delivery desk", "Hub & carrier sign-off", "The contract can't see a potato. Two independent signatures — hub and carrier — turn a physical delivery into an on-chain fact.")
    funded = [a for a in p.agreements.values() if a.state == "Funded"]
    delivered = [a for a in p.agreements.values() if a.state == "Delivered"]
    t1, t2 = st.tabs([f"Arriving ({len(funded)})", f"In challenge window ({len(delivered)})"])
    with t1:
        if not funded:
            empty("🚚", "No funded lots waiting. Advance the day — open lots fill up as households order.")
        for a in funded:
            with st.container(border=True):
                c1, c2 = st.columns([1.2, 1.5], gap="large")
                with c1:
                    st.markdown(f"<div style='font-size:34px'>{a.emoji}</div><b>{a.product}</b> · {producer_name(p, a.producer_key)}"
                                f"<div class='pl-muted pl-tiny'>{a.units_total} × {a.unit_label} · due day {a.delivery_deadline} "
                                f"({days_left(p, a.delivery_deadline)})</div><div style='margin-top:8px'>{steps(a)}</div>", unsafe_allow_html=True)
                with c2:
                    if not a.hub_signed:
                        acc = st.slider("Units accepted after weighing & grading", 0, a.units_total, a.units_total, key=f"acc_{a.id}")
                        note = st.text_input("Inspection note", "Weighed and graded, cold chain OK", key=f"note_{a.id}")
                        temp = st.checkbox("Temperature log within range", True, key=f"temp_{a.id}")
                        if st.button("✍️ Sign as hub", key=f"hub_{a.id}", type="primary"):
                            act(lambda: p.hub_attest(a.id, acc, note, temp), "Hub attestation signed — evidence hash recorded", "✍️")
                    else:
                        st.success(f"Hub signed: {a.accepted_units}/{a.units_total} accepted · evidence {a.evidence_hash[:14]}…")
                    if not a.carrier_signed:
                        if st.button("🚚 Sign as carrier", key=f"car_{a.id}"):
                            act(lambda: p.carrier_attest(a.id), "Carrier attestation signed", "🚚")
                    else:
                        st.success("Carrier signed")
    with t2:
        if not delivered:
            empty("⏳", "Nothing in a challenge window.")
        for a in delivered:
            with st.container(border=True):
                c1, c2 = st.columns([2, 1], vertical_alignment="center")
                open_ = p.day <= a.challenge_end
                c1.markdown(f"**{a.emoji} {a.product}** — {a.accepted_units}/{a.units_total} accepted  \n"
                            f"<span class='pl-muted pl-small'>Challenge window {'open until day ' + str(a.challenge_end) if open_ else 'closed — ready to settle'}</span>",
                            unsafe_allow_html=True)
                if c2.button("Settle now", key=f"settle_{a.id}", type="primary", disabled=open_, width="stretch",
                             help="Anyone can call settle once the window closes"):
                    act(lambda: p.settle(a.id), f"{a.product} settled — producer paid, refunds sent", "🎉")


# =============================================================================== ARBITRATION

def page_arbiter():
    p = pool()
    header("Arbitration", "Bounded by design", "A panel of three — member, producer college, independent mediator. They can release, refund or split. They cannot send money anywhere else.")
    cases = [a for a in p.agreements.values() if a.state == "Challenged"]
    if not cases:
        empty("⚖️", "No open disputes. Members can challenge a delivered lot from <b>Your orders</b> during its window.")
    for a in cases:
        with st.container(border=True):
            c1, c2 = st.columns([1.2, 1], gap="large")
            with c1:
                st.markdown(f"<div style='font-size:30px'>{a.emoji}</div><b>#{a.id} {a.product}</b> · {producer_name(p, a.producer_key)}"
                            f"<div class='pl-small' style='margin-top:8px'>Hub accepted <b>{a.accepted_units}/{a.units_total}</b> · note: “{esc(a.hub_signed['note'])}”</div>"
                            f"<div class='pl-small'>Challenge: “{esc(a.challenge_reason)}”</div>"
                            f"<div class='pl-tiny pl-muted' style='margin-top:6px'>Evidence <span class='pl-hash'>{a.evidence_hash[:18]}…</span> · in escrow {eur(a.escrow)}</div>",
                            unsafe_allow_html=True)
            with c2:
                out = st.radio("Ruling", ["Release", "Refund", "Split"], horizontal=True, key=f"rule_{a.id}")
                split = 50
                if out == "Split":
                    split = st.slider("Share of accepted value to producer", 0, 100, 60, 5, key=f"split_{a.id}", format="%d%%")
                pay = a.accepted_units * a.producer_price * (split if out == "Split" else (100 if out == "Release" else 0)) // 100
                st.caption(f"Producer would receive {eur(pay)}; the rest returns to the members who ordered.")
                reason = st.text_input("Written reason (stored off-chain, hashed)", key=f"rr_{a.id}")
                if st.button("Sign ruling", key=f"res_{a.id}", type="primary"):
                    act(lambda: p.resolve(a.id, out, split * 100, reason), f"Ruling recorded: {out}", "⚖️")


# =============================================================================== GOVERNANCE

PARAMS = {
    "premium_bps": ("Fair-price premium to producers", "%", 100, 0, 1500),
    "fee_bps": ("Plenti service fee", "%", 100, 0, FEE_CAP_BPS),
    "lot_cap": ("Maximum lot size", "€", 100, 100_000, 5_000_000),
    "dispute_days": ("Challenge window", "days", 1, 1, 7),
    "quorum_bps": ("Quorum", "%", 100, 500, 6000),
}


def fmt_param(k, v):
    label, unit, div, *_ = PARAMS[k]
    return f"€{v/div:,.0f}" if unit == "€" else (f"{v/div:g}%" if unit == "%" else f"{v} {unit}")


def page_governance():
    p = pool()
    header("Governance", "One member. One vote. Real consequences.", "Passed proposals change the contracts' parameters after a public timelock. The treasury cannot act outside them.")
    quorum = len(p.members) * p.params["quorum_bps"] // 10_000
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        props = sorted(p.proposals.values(), key=lambda x: ({"Active": 0, "Queued": 1, "Executed": 2, "Defeated": 3}[x.status], -x.id))
        if not props:
            empty("🗳️", "No proposals yet.")
        for pr in props:
            yes, no = pr.tally()
            n = yes + no
            with st.container(border=True):
                st.markdown(f"<div class='pl-row'><div class='pl-kicker'>P{pr.id} · proposed by {'you' if pr.proposer == ME else short(p.member_addr(pr.proposer))}</div>{badge(pr.status)}</div>"
                            f"<div style='font-weight:600;font-size:1.12rem;margin:4px 0'>{esc(pr.title)}</div>"
                            f"<div class='pl-muted pl-small'>{esc(pr.effect_note)}</div>", unsafe_allow_html=True)
                yp = yes / n * 100 if n else 0
                qpos = min(100, quorum / max(1, len(p.members)) * 100)
                st.markdown(f"""<div style='margin-top:12px' class='pl-row pl-small'><span>Yes <b>{yes}</b> · No <b>{no}</b></span>
                    <span class='pl-muted'>Turnout {n}/{len(p.members)} · quorum {quorum}</span></div>
                    <div class='pl-vote' style='margin-top:6px'><i style='width:{yp:.1f}%'></i></div>
                    <div class='pl-tiny pl-muted' style='margin-top:4px'>{yp:.0f}% in favour · turnout {n/len(p.members)*100:.0f}% (needs {qpos:.0f}%)</div>""",
                            unsafe_allow_html=True)
                if pr.status == "Active":
                    voted = ME in pr.votes
                    b1, b2, b3 = st.columns([1, 1, 2], vertical_alignment="center")
                    if voted:
                        b3.markdown(f"<span class='pl-small'>You voted <b>{'yes' if pr.votes[ME] else 'no'}</b> ✓</span>", unsafe_allow_html=True)
                    if b1.button("Vote yes", key=f"y_{pr.id}", type="primary", disabled=voted, width="stretch"):
                        act(lambda: p.vote(ME, pr.id, True), "Vote recorded — yes", "🗳️")
                    if b2.button("Vote no", key=f"n_{pr.id}", disabled=voted, width="stretch"):
                        act(lambda: p.vote(ME, pr.id, False), "Vote recorded — no", "🗳️")
                    if not voted:
                        b3.caption(f"Voting closes after day {pr.vote_end}")
                elif pr.status == "Queued":
                    ready = p.day >= pr.eta
                    c1, c2 = st.columns([2, 1], vertical_alignment="center")
                    c1.markdown(f"<span class='pl-small'>⏳ Timelock — executable from day {pr.eta}{' (now)' if ready else f' · {pr.eta - p.day} day(s) left'}</span>", unsafe_allow_html=True)
                    if c2.button("Execute", key=f"x_{pr.id}", type="primary", disabled=not ready, width="stretch"):
                        act(lambda: p.execute(pr.id), f"P{pr.id} executed on-chain", "⚡")
    with right:
        st.markdown("#### Current rules")
        rows = "".join(f"<div class='pl-row pl-small' style='padding:7px 0;border-bottom:1px solid {SAND}'><span>{PARAMS[k][0]}</span><b>{fmt_param(k, p.params[k])}</b></div>" for k in PARAMS)
        card(rows + f"<div class='pl-tiny pl-muted' style='margin-top:8px'>Fee hard cap in code: {FEE_CAP_BPS/100:.0f}% — no vote can exceed it.</div>")
        st.write("")
        st.markdown("#### New proposal")
        kind = st.radio("Type", ["Change a rule", "Approve a producer"], horizontal=True, key="pp_kind", label_visibility="collapsed")
        if kind == "Change a rule":
            k = st.selectbox("Rule", list(PARAMS), format_func=lambda x: PARAMS[x][0], key="pp_param")
            label, unit, div, lo, hi = PARAMS[k]
            cur = p.params[k] / div
            step = 0.5 if unit == "%" else (1.0 if unit == "days" else 500.0)
            val = st.slider(f"New value ({unit})", float(lo / div), float(hi / div), float(cur), step, key=f"pp_val_{k}")
            note = ""
            if k == "premium_bps":
                s0, s1 = net_saving(0.32, 11, 13, cur / 100), net_saving(0.32, 11, 13, val / 100)
                note = f"Member saving {s0*100:.1f}% → {s1*100:.1f}% at the 1,000-household baseline"
                st.markdown(f"<div class='pl-small'>Effect: {note}</div>", unsafe_allow_html=True)
            elif k == "fee_bps":
                note = f"Fee on a €100 basket: €{cur:.2f} → €{val:.2f}"
                st.markdown(f"<div class='pl-small'>Effect: {note}</div>", unsafe_allow_html=True)
            title = st.text_input("Title", f"Set {label.lower()} to {val:g}{'%' if unit == '%' else (' ' + unit if unit != '€' else '')}" if unit != "€" else f"Set {label.lower()} to €{val:,.0f}", key=f"pp_title_{k}_{val}")
            if st.button("Submit proposal", type="primary", key="pp_submit", width="stretch"):
                act(lambda: p.propose(ME, title, "set_param", k, int(round(val * div)), note), "Proposal submitted — voting open for 3 days", "📨")
        else:
            pending = [k for k, v in p.producers.items() if not v.approved]
            if not pending:
                st.info("Every producer is already approved.")
            else:
                k = st.selectbox("Producer", pending, format_func=lambda x: p.producers[x].name, key="pp_prod")
                if st.button("Submit proposal", type="primary", key="pp_submit2", width="stretch"):
                    act(lambda: p.propose(ME, f"Approve {p.producers[k].name} as a supplier", "approve_producer", k, True,
                                          p.producers[k].bio), "Proposal submitted", "📨")


# =============================================================================== SAVINGS

def page_savings():
    p = pool()
    header("Savings", "What buying together is worth", "Measured against a published benchmark: the same items' median shelf price in three nearby stores.")
    recs = p.member_spend.get(ME, {})
    paid, retail = my_savings(p)
    c = st.columns(3, gap="medium")
    with c[0]:
        card(f'<div class="pl-kicker">You paid</div>{stat(eur(paid), "for settled orders, incl. fees")}', delay=1)
    with c[1]:
        card(f'<div class="pl-kicker">Retail value</div>{stat(eur(retail), "same items at the benchmark")}', delay=2)
    with c[2]:
        pct = (1 - paid / retail) * 100 if retail else 0
        card(f'<div class="pl-kicker">Saved</div>{stat(f"{eur(retail - paid)} · {pct:.1f}%", "realised, not projected")}', cls="forest", delay=3)
    st.write("")
    if not recs:
        empty("📈", "Savings appear once your orders settle.")
    else:
        rows = []
        for aid, r in recs.items():
            a = p.agreements[aid]
            rows.append({"Item": f"{a.emoji} {a.product}", "You paid": r["paid"] / 100, "Retail": r["retail"] / 100})
        df = pd.DataFrame(rows)
        fig = go.Figure()
        fig.add_bar(name="Retail benchmark", x=df["Item"], y=df["Retail"], marker_color=STONE, marker_cornerradius=8)
        fig.add_bar(name="You paid", x=df["Item"], y=df["You paid"], marker_color=GREEN, marker_cornerradius=8)
        fig.update_layout(barmode="group", bargap=.35, legend=dict(orientation="h", y=1.12))
        fig.update_yaxes(tickprefix="€")
        st.plotly_chart(style_fig(fig, 340), key="sav_chart")
    st.markdown("#### Pool-wide")
    allp = sum(r["paid"] for m in p.member_spend.values() for r in m.values())
    allr = sum(r["retail"] for m in p.member_spend.values() for r in m.values())
    if allr:
        st.markdown(f"<div class='pl-small'>Across all settled lots, households paid <b>{eur(allp)}</b> for food worth <b>{eur(allr)}</b> at retail — "
                    f"<b style='color:{GREEN}'>{(1-allp/allr)*100:.1f}%</b> saved after logistics, fee and reserve.</div>", unsafe_allow_html=True)


# =============================================================================== ECONOMICS LAB

def page_lab():
    header("Economics lab", "Will a pool actually save money?", "The white paper's model, live. Every input is an assumption you can change — that is the point.")
    left, right = st.columns([1, 1.6], gap="large")
    with left:
        with st.container(border=True):
            hh = st.slider("Households", 100, 20_000, 1_000, 100, key="lab_hh")
            contrib = st.slider("Monthly budget per household (€)", 40, 250, 100, 10, key="lab_c")
            disc = st.slider("Gross sourcing discount vs shelf", 10, 45, 32, 1, format="%d%%", key="lab_d")
            logi = st.slider("Logistics per €100", 4.0, 22.0, 11.0, 0.5, format="€%.1f", key="lab_l")
            fee = st.slider("Plenti fee", 0.0, 8.0, 5.0, 0.5, format="%.1f%%", key="lab_f")
            prem = st.slider("Fair-price premium to producers", 0.0, 10.0, 0.0, 0.5, format="%.1f%%", key="lab_p")
            opex = st.slider("Plenti operating cost / month (€k)", 10, 120, 45, 5, key="lab_o")
    other = 3 + 2 + 1 + fee + 2
    s = net_saving(disc / 100, logi, other, prem / 100)
    food = 100 - logi - other
    vol = hh * contrib
    rev = vol * fee / 100
    be = opex * 1000 / (contrib * fee / 100) if fee else float("inf")
    with right:
        c = st.columns(3)
        col = GREEN if s > 0 else "#C8402C"
        with c[0]:
            card(stat(f"{s*100:+.1f}%", "net saving vs retail", col), delay=1)
        with c[1]:
            card(stat(f"€{vol/1000:,.0f}k", "monthly purchasing volume"), delay=2)
        with c[2]:
            card(stat(f"{be:,.0f}" if be != float('inf') else "∞", "households to break even", APRICOT if be > hh else GREEN), delay=3)
        st.write("")
        st.markdown("**Where every €100 goes**")
        st.markdown(split_bar([("Food (producers)", food, GREEN), ("Logistics", logi, MINT), ("Spoilage", 3, "#D9D3C4"),
                               ("Packaging", 2, "#C9C2B2"), ("Payments", 1, "#8A948F"), ("Plenti fee", fee, APRICOT), ("Reserve", 2, FOREST)]),
                    unsafe_allow_html=True)
        verdict = ("✅ Members save money and Plenti covers its costs." if s > 0 and be <= hh else
                   "⚠️ Members save, but Plenti needs more households to cover its costs." if s > 0 else
                   "❌ At these numbers members would pay more than at the supermarket.")
        st.markdown(f"<div class='pl-card sand' style='margin-top:14px;padding:14px 18px'><b>{verdict}</b><div class='pl-small pl-muted' style='margin-top:4px'>"
                    f"Plenti revenue €{rev:,.0f}/month vs costs €{opex*1000:,.0f}/month · €{contrib} of food budget buys €{contrib*food/((1-disc/100)*(1+prem/100))/100:,.2f} at shelf prices.</div></div>",
                    unsafe_allow_html=True)
    st.write("")
    t1, t2 = st.tabs(["Sensitivity map", "Scale curve"])
    with t1:
        discs = list(range(20, 42, 2))
        logs = [x / 2 for x in range(8, 41, 3)]
        z = [[net_saving(d / 100, L, other, prem / 100) * 100 for L in logs] for d in discs]
        fig = go.Figure(go.Heatmap(z=z, x=[f"€{L:g}" for L in logs], y=[f"{d}%" for d in discs], zmid=0,
                                   colorscale=[[0, "#E5533D"], [0.45, "#FBE3DC"], [0.5, "#F7F5EF"], [0.6, "#CDEBD9"], [1, FOREST]],
                                   text=[[f"{v:+.0f}%" for v in r] for r in z], texttemplate="%{text}", textfont=dict(size=11),
                                   hovertemplate="Discount %{y} · logistics %{x}<br>Net saving %{z:.1f}%<extra></extra>",
                                   colorbar=dict(title="Saving", ticksuffix="%")))
        fig.add_trace(go.Scatter(x=[f"€{min(logs, key=lambda L: abs(L-logi)):g}"], y=[f"{min(discs, key=lambda d: abs(d-disc))}%"], mode="markers",
                                 marker=dict(size=26, symbol="square-open", color=INK, line=dict(width=3)), hoverinfo="skip", showlegend=False))
        fig.update_xaxes(title="Logistics cost per €100")
        fig.update_yaxes(title="Gross discount vs shelf")
        st.plotly_chart(style_fig(fig, 440), key="heat")
    with t2:
        xs = list(range(100, 20_001, 250))

        def scale_model(n):  # anchored to the white paper's three scale points, interpolated on log(households)
            import math
            pts = [(100, 0.22, 18.0), (1_000, 0.32, 11.0), (10_000, 0.36, 8.0)]
            n = min(max(n, 100), 10_000)
            for (n0, d0, l0), (n1, d1, l1) in zip(pts, pts[1:]):
                if n <= n1:
                    k = (math.log(n) - math.log(n0)) / (math.log(n1) - math.log(n0))
                    return net_saving(d0 + (d1 - d0) * k, l0 + (l1 - l0) * k, other, prem / 100) * 100
            return net_saving(0.36, 8.0, other, prem / 100) * 100
        ys = [scale_model(n) for n in xs]
        fig = go.Figure()
        fig.add_hrect(y0=min(ys + [0]) - 2, y1=0, fillcolor="rgba(229,83,61,.08)", line_width=0)
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=GREEN, width=3, shape="spline"),
                                 fill="tozeroy", fillcolor="rgba(28,107,72,.10)", hovertemplate="%{x:,} households<br>%{y:.1f}% saving<extra></extra>"))
        fig.add_vline(x=hh, line=dict(color=APRICOT, dash="dash"), annotation_text="your pool", annotation_position="top")
        fig.update_xaxes(title="Households in the network")
        fig.update_yaxes(title="Net saving", ticksuffix="%")
        st.plotly_chart(style_fig(fig, 400, showlegend=False), key="scale")
        st.caption("Illustrative, anchored to the white paper: 100 households (22% discount, €18 logistics), 1,000 (32%, €11), 10,000 (36%, €8); flat beyond 10,000.")
