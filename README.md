# Plenti — Streamlit prototype

A working prototype of Plenti, the community food purchasing cooperative described in the white paper.
The smart contracts (PoolVault, PurchaseAgreement, Governance, delivery attestations) are **simulated in Python**
with a hash-linked ledger, so every button really moves money between accounts and every rule is enforced.
No real money, blockchain, members or producers are involved; all names are fictional.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Opens at http://localhost:8501. To put it online for free, push this folder to GitHub and deploy it on
Streamlit Community Cloud (share.streamlit.io) with `app.py` as the entry point.

## What you can do

| Page | What works |
|---|---|
| Home | Animated pool overview, your budget, savings, lots closing soon, one-click add to basket |
| Market | Filter/sort lots, add quantities, sticky basket with "where your money goes" split, commit into contracts |
| Your orders | Live lifecycle stepper per order, cancel while open, file a challenge during the delivery window |
| Wallet | Top up (SEPA/card → EURC), withdraw unreserved balance, personal on-chain activity |
| Savings | Realised savings vs the retail benchmark, per item and pool-wide |
| Governance | Vote (one member, one vote), propose rule changes with live effect preview, timelock, execute; fee hard cap enforced |
| Producer portal | Switch producer, post offers (lot cap, approval and bond enforced), see funds locked before harvest |
| Delivery desk | Hub weighs/grades and signs, carrier signs, challenge window, settle |
| Arbitration | Release / Refund / Split rulings — funds can't go anywhere else |
| Treasury & ledger | Money flows, searchable ledger, one-click invariant verification, tamper-detection demo |
| Agreements | Every contract's terms, attestations, evidence hash and settlement |
| Producers | Profiles with track records built from attestations |
| Economics lab | The white paper's model with sliders, sensitivity heatmap and scale curve |

**Time** is simulated: *Next day* / *+3 days* in the sidebar lets other households order and vote,
closes votes, and enforces funding and delivery deadlines (automatic refunds, slashed bonds).
*Reset demo* starts over.

## Suggested demo path (5 minutes)

1. **Market** → add potatoes and tomatoes → *Commit*.
2. **Next day** a few times → watch lots fill to *Funded* in the activity feed.
3. **Delivery desk** → accept slightly fewer units than delivered → sign as hub and carrier.
4. **Your orders** → *Report a problem* (if you ordered that lot) → **Arbitration** → *Split*.
   Or wait out the window and *Settle now*.
5. **Treasury** → *Run verification*, then try *Tamper with a copy*.
6. **Governance** → vote on the fair-price premium, advance days, *Execute*, then post a new offer in the **Producer portal** and see the higher member price (existing lots keep their locked terms).

## Structure

```
app.py                 navigation, sidebar clock, live feed
plenti/engine.py       protocol simulator: contracts, state machine, governance, invariants
plenti/views.py        all pages
plenti/ui.py           design system: CSS, animations, components, chart theme
tests/test_app.py      engine reverts + Streamlit AppTest for every page and the full flow
```

Run the tests with `python tests/test_app.py`.
