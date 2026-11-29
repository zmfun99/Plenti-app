"""
Plenti protocol simulator.

A faithful, in-memory model of the contracts described in the Plenti white paper:
  - Chain           : append-only, hash-linked transaction log (stands in for Base / Ethereum)
  - PoolVault       : member balances, allowlisted asset (EURC), fee cap, lot cap
  - PurchaseAgreement: one per lot — escrow, delivery attestations, challenge window,
                       bounded arbitration, settlement with pro-rata refunds
  - Governance      : one member, one vote; quorum; timelock; executes parameter changes

All money is integer euro-cents. Every function that moves money writes a transaction,
and `check_invariants()` proves that nothing is created or lost.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional

# ----------------------------------------------------------------------------- helpers

def addr(name: str) -> str:
    """Deterministic pseudo-address for an account name (no personal data on-chain)."""
    return "0x" + hashlib.sha256(name.encode()).hexdigest()[:40]


def short(a: str) -> str:
    return a[:6] + "…" + a[-4:]


def eur(cents: int, decimals: bool = True) -> str:
    sign = "−" if cents < 0 else ""
    v = abs(cents) / 100
    return f"{sign}€{v:,.2f}" if decimals else f"{sign}€{v:,.0f}"


class ContractError(Exception):
    """Raised when a call would break a contract rule (the transaction 'reverts')."""


# ----------------------------------------------------------------------------- chain

@dataclass
class Tx:
    idx: int
    day: int
    kind: str
    frm: str
    to: str
    amount: int
    memo: str
    prev_hash: str
    hash: str = ""

    def payload(self) -> str:
        return json.dumps([self.idx, self.day, self.kind, self.frm, self.to, self.amount, self.memo, self.prev_hash])


class Chain:
    GENESIS = "0x" + "0" * 64

    def __init__(self):
        self.txs: List[Tx] = []

    def add(self, day: int, kind: str, frm: str, to: str, amount: int, memo: str) -> Tx:
        prev = self.txs[-1].hash if self.txs else self.GENESIS
        tx = Tx(len(self.txs), day, kind, frm, to, amount, memo, prev)
        tx.hash = "0x" + hashlib.sha256(tx.payload().encode()).hexdigest()
        self.txs.append(tx)
        return tx

    def verify(self) -> tuple[bool, Optional[int]]:
        prev = self.GENESIS
        for t in self.txs:
            if t.prev_hash != prev:
                return False, t.idx
            h = "0x" + hashlib.sha256(t.payload().encode()).hexdigest()
            if h != t.hash:
                return False, t.idx
            prev = t.hash
        return True, None


# ----------------------------------------------------------------------------- domain objects

COST_SHARES = {  # share of each euro a member commits (basis points). Producer share is the remainder.
    "logistics": 1100, "spoilage": 300, "packaging": 200, "payments": 100,
}
FEE_CAP_BPS = 800          # hard cap in code: governance can never set the fee above 8%
STATES = ["Open", "Funded", "Delivered", "Challenged", "Settled", "Expired", "Defaulted"]


@dataclass
class Producer:
    key: str
    name: str
    farm: str
    place: str
    hectares: int
    since: str
    bio: str
    color: str
    approved: bool = True

    @property
    def address(self) -> str:
        return addr("producer:" + self.key)


@dataclass
class Attestation:
    uid: str
    agreement_id: int
    role: str          # hub | carrier | producer | arbiter
    signer: str
    day: int
    data: dict


@dataclass
class Agreement:
    id: int
    product: str
    emoji: str
    category: str
    producer_key: str
    unit_label: str            # e.g. "5 kg bag"
    units_total: int
    producer_price: int        # cents per unit paid to the producer
    retail_ref: int            # cents per unit, retail benchmark
    gross_price: int           # cents per unit a member pays (incl. logistics, fee, reserve)
    fee_bps: int
    reserve_bps: int
    created_day: int
    funding_deadline: int
    delivery_deadline: int
    state: str = "Open"
    commitments: Dict[str, int] = field(default_factory=dict)   # member -> units
    hub_signed: Optional[dict] = None
    carrier_signed: bool = False
    accepted_units: Optional[int] = None
    evidence_hash: Optional[str] = None
    challenge_end: Optional[int] = None
    challenger: Optional[str] = None
    challenge_reason: str = ""
    ruling: Optional[dict] = None
    settlement: Optional[dict] = None
    escrow: int = 0            # cents currently held by this agreement
    bond: int = 0

    @property
    def address(self) -> str:
        return addr(f"agreement:{self.id}")

    @property
    def units_committed(self) -> int:
        return sum(self.commitments.values())

    @property
    def progress(self) -> float:
        return self.units_committed / self.units_total if self.units_total else 0

    @property
    def total_producer_value(self) -> int:
        return self.units_total * self.producer_price


@dataclass
class Proposal:
    id: int
    title: str
    kind: str                  # set_param | approve_producer
    target: str
    value: object
    proposer: str
    created_day: int
    vote_end: int
    status: str = "Active"     # Active | Queued | Executed | Defeated
    eta: Optional[int] = None
    votes: Dict[str, bool] = field(default_factory=dict)
    effect_note: str = ""

    def tally(self):
        yes = sum(1 for v in self.votes.values() if v)
        return yes, len(self.votes) - yes


# ----------------------------------------------------------------------------- the protocol

class Pool:
    """One purchasing pool: vault + agreements + governance on a shared chain."""

    ME = "Inès"

    def __init__(self, name: str = "Rouen Rive Gauche", seed: int = 11):
        self.name = name
        self.rng = random.Random(seed)
        self.day = 0
        self.chain = Chain()
        self.params = {
            "fee_bps": 500, "reserve_bps": 200, "lot_cap": 800_000,  # €8,000
            "dispute_days": 2, "quorum_bps": 2500, "timelock_days": 2,
            "premium_bps": 0, "contribution": 10_000,
        }
        self.balances: Dict[str, int] = {}       # free member balances in the vault (EURC cents)
        self.deposited: Dict[str, int] = {}      # lifetime deposits
        self.members: List[str] = []
        self.accounts: Dict[str, int] = {"fee": 0, "reserve": 0, "operations": 0}
        self.producer_paid: Dict[str, int] = {}
        self.producers: Dict[str, Producer] = {}
        self.agreements: Dict[int, Agreement] = {}
        self.attestations: List[Attestation] = []
        self.proposals: Dict[int, Proposal] = {}
        self.external_minted = 0    # euros that entered via the ramp
        self.external_redeemed = 0  # euros that left via the ramp (withdrawals + producer payouts)
        self.member_spend: Dict[str, Dict[int, dict]] = {}   # member -> agreement -> {paid, retail}
        self.notifications: List[dict] = []

    # ---------------- addresses
    VAULT = addr("contract:PoolVault")
    GOV = addr("contract:Governance")
    RAMP = addr("partner:LicensedRamp")
    FEE = addr("plenti:fee")
    RESERVE = addr("coop:reserve")
    OPS = addr("ops:hub-logistics")

    def member_addr(self, m: str) -> str:
        return addr("member:" + m)

    def notify(self, text: str, kind: str = "info"):
        self.notifications.insert(0, {"day": self.day, "text": text, "kind": kind})
        self.notifications = self.notifications[:40]

    # ---------------- membership & wallet
    def join(self, member: str):
        if member in self.members:
            raise ContractError("Already a member")
        self.members.append(member)
        self.balances[member] = 0
        self.deposited[member] = 0
        self.member_spend[member] = {}
        self.chain.add(self.day, "Join", self.member_addr(member), self.GOV, 0, "membership minted (non-transferable)")

    def deposit(self, member: str, cents: int, via: str = "SEPA"):
        if cents <= 0:
            raise ContractError("Amount must be positive")
        if member not in self.members:
            raise ContractError("Not a member")
        self.external_minted += cents
        self.chain.add(self.day, "Mint", self.RAMP, self.member_addr(member), cents, f"{via} → EURC via licensed ramp")
        self.chain.add(self.day, "Deposit", self.member_addr(member), self.VAULT, cents, "budget into PoolVault")
        self.balances[member] += cents
        self.deposited[member] += cents

    def withdraw(self, member: str, cents: int):
        if cents <= 0:
            raise ContractError("Amount must be positive")
        if cents > self.balances.get(member, 0):
            raise ContractError("Only unreserved balance can be withdrawn")
        self.balances[member] -= cents
        self.external_redeemed += cents
        self.chain.add(self.day, "Withdraw", self.VAULT, self.member_addr(member), cents, "unreserved balance returned")
        self.chain.add(self.day, "Redeem", self.member_addr(member), self.RAMP, cents, "EURC → bank account")

    # ---------------- producers & offers
    def add_producer(self, p: Producer):
        self.producers[p.key] = p

    def gross_unit_price(self, producer_price: int) -> int:
        other = sum(COST_SHARES.values()) + self.params["fee_bps"] + self.params["reserve_bps"]
        premium = producer_price * self.params["premium_bps"] // 10_000
        base = producer_price + premium
        return -(-base * 10_000 // (10_000 - other))   # ceil

    def create_offer(self, producer_key: str, product: str, emoji: str, category: str, unit_label: str,
                     units_total: int, producer_price: int, retail_ref: int,
                     funding_days: int = 4, delivery_days: int = 9) -> Agreement:
        p = self.producers.get(producer_key)
        if not p:
            raise ContractError("Unknown producer")
        if not p.approved:
            raise ContractError("Producer is not on the pool's approved list — needs a governance vote")
        if units_total <= 0 or producer_price <= 0:
            raise ContractError("Quantity and price must be positive")
        premium = producer_price * self.params["premium_bps"] // 10_000
        paid_price = producer_price + premium
        if paid_price * units_total > self.params["lot_cap"]:
            raise ContractError(f"Lot exceeds the voted cap of {eur(self.params['lot_cap'], False)}")
        aid = len(self.agreements) + 1
        a = Agreement(
            id=aid, product=product, emoji=emoji, category=category, producer_key=producer_key,
            unit_label=unit_label, units_total=units_total, producer_price=paid_price, retail_ref=retail_ref,
            gross_price=self.gross_unit_price(producer_price), fee_bps=self.params["fee_bps"],
            reserve_bps=self.params["reserve_bps"], created_day=self.day,
            funding_deadline=self.day + funding_days, delivery_deadline=self.day + delivery_days,
        )
        a.bond = max(2_000, a.total_producer_value // 50)   # 2% refundable bond
        self.agreements[aid] = a
        self.chain.add(self.day, "Offer", p.address, a.address, 0,
                       f"#{aid} {units_total}× {unit_label} {product} @ {eur(paid_price)}")
        self.chain.add(self.day, "Bond", p.address, a.address, a.bond, "refundable supplier bond")
        self.external_minted += a.bond
        self.notify(f"New offer: {product} from {p.name}", "offer")
        return a

    # ---------------- purchasing
    def commit(self, member: str, aid: int, units: int):
        a = self._agreement(aid)
        if a.state != "Open":
            raise ContractError(f"Agreement is {a.state}; commitments are closed")
        if self.day > a.funding_deadline:
            raise ContractError("Funding deadline has passed")
        if units <= 0:
            raise ContractError("Choose at least one unit")
        if a.units_committed + units > a.units_total:
            raise ContractError(f"Only {a.units_total - a.units_committed} units left in this lot")
        cost = units * a.gross_price
        if self.balances.get(member, 0) < cost:
            raise ContractError(f"Insufficient balance: need {eur(cost)}, have {eur(self.balances.get(member, 0))}")
        self.balances[member] -= cost
        a.escrow += cost
        a.commitments[member] = a.commitments.get(member, 0) + units
        self.chain.add(self.day, "Commit", self.VAULT, a.address, cost, f"{member_tag(member)} reserves {units}× #{aid}")
        if a.units_committed == a.units_total:
            a.state = "Funded"
            self.chain.add(self.day, "Activate", a.address, a.address, 0, f"#{aid} threshold met — funds locked")
            self.notify(f"{a.product} lot fully funded — producer can harvest", "funded")
        return cost

    def cancel_commitment(self, member: str, aid: int):
        a = self._agreement(aid)
        if a.state != "Open":
            raise ContractError("Only commitments on open lots can be cancelled")
        units = a.commitments.pop(member, 0)
        if not units:
            raise ContractError("No commitment to cancel")
        amt = units * a.gross_price
        a.escrow -= amt
        self.balances[member] += amt
        self.chain.add(self.day, "Release", a.address, self.VAULT, amt, f"{member_tag(member)} cancels {units}× #{aid}")

    # ---------------- delivery & verification
    def hub_attest(self, aid: int, accepted_units: int, note: str, temp_ok: bool = True):
        a = self._agreement(aid)
        if a.state != "Funded":
            raise ContractError("Only funded agreements can receive a delivery")
        if not 0 <= accepted_units <= a.units_total:
            raise ContractError("Accepted quantity out of range")
        ev = {"accepted": accepted_units, "note": note, "temp_ok": temp_ok, "day": self.day}
        a.evidence_hash = "0x" + hashlib.sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest()
        a.hub_signed = ev
        a.accepted_units = accepted_units
        self._attest(a, "hub", "Hub Saint-Sever", {"accepted_units": accepted_units, "evidence": a.evidence_hash})
        self._maybe_delivered(a)

    def carrier_attest(self, aid: int):
        a = self._agreement(aid)
        if a.state != "Funded":
            raise ContractError("Only funded agreements can receive a delivery")
        if a.carrier_signed:
            raise ContractError("Carrier already signed")
        a.carrier_signed = True
        self._attest(a, "carrier", "Carrier Normandie Fret", {"delivered": True})
        self._maybe_delivered(a)

    def _maybe_delivered(self, a: Agreement):
        if a.hub_signed and a.carrier_signed:
            a.state = "Delivered"
            a.challenge_end = self.day + self.params["dispute_days"]
            self.chain.add(self.day, "Delivered", a.address, a.address, 0,
                           f"#{a.id} {a.accepted_units}/{a.units_total} accepted · challenge until day {a.challenge_end}")
            self.notify(f"{a.product} delivered — {a.accepted_units}/{a.units_total} accepted. Challenge window open.", "delivered")

    def _attest(self, a: Agreement, role: str, signer: str, data: dict):
        uid = "0x" + hashlib.sha256(f"{a.id}{role}{self.day}{len(self.attestations)}".encode()).hexdigest()[:16]
        self.attestations.append(Attestation(uid, a.id, role, signer, self.day, data))
        self.chain.add(self.day, "Attest", addr("attester:" + signer), a.address, 0, f"{role} attestation {uid[:10]}…")

    def challenge(self, member: str, aid: int, reason: str):
        a = self._agreement(aid)
        if a.state != "Delivered":
            raise ContractError("Only delivered lots inside the window can be challenged")
        if self.day > a.challenge_end:
            raise ContractError("Challenge window has closed")
        if member not in a.commitments:
            raise ContractError("Only members who ordered from this lot can challenge it")
        a.state = "Challenged"
        a.challenger = member
        a.challenge_reason = reason or "No reason given"
        self.chain.add(self.day, "Challenge", self.member_addr(member), a.address, 0,
                       f"#{aid} disputed · evidence {hashlib.sha256(reason.encode()).hexdigest()[:10]}")
        self.notify(f"{a.product} lot challenged — funds frozen for arbitration", "challenge")

    def resolve(self, aid: int, outcome: str, split_bps: int = 5000, reason: str = ""):
        a = self._agreement(aid)
        if a.state != "Challenged":
            raise ContractError("Nothing to arbitrate")
        if outcome not in ("Release", "Refund", "Split"):
            raise ContractError("Arbiters may only Release, Refund or Split")
        split_bps = max(0, min(10_000, int(split_bps)))
        a.ruling = {"outcome": outcome, "split_bps": split_bps, "reason": reason, "day": self.day}
        self._attest(a, "arbiter", "Arbitration panel", a.ruling)
        if outcome == "Release":
            pay_units = a.accepted_units
            self._settle(a, pay_units * 10_000)
        elif outcome == "Refund":
            self._settle(a, 0)
        else:
            self._settle(a, a.accepted_units * split_bps)

    def settle(self, aid: int):
        a = self._agreement(aid)
        if a.state != "Delivered":
            raise ContractError("Only delivered lots can settle")
        if self.day <= a.challenge_end:
            raise ContractError(f"Challenge window is open until day {a.challenge_end}")
        self._settle(a, a.accepted_units * 10_000)

    def _settle(self, a: Agreement, pay_units_x10k: int):
        """Pay producer for (pay_units_x10k/10000) units, refund the rest pro-rata. Every cent accounted for."""
        gross_paid = a.gross_price * pay_units_x10k // 10_000          # portion of escrow consumed by purchase
        producer_amt = a.producer_price * pay_units_x10k // 10_000
        fee_amt = gross_paid * a.fee_bps // 10_000
        reserve_amt = gross_paid * a.reserve_bps // 10_000
        ops_amt = gross_paid - producer_amt - fee_amt - reserve_amt    # logistics, spoilage, packaging, payments
        refund_pool = a.escrow - gross_paid
        p = self.producers[a.producer_key]

        if producer_amt:
            self.chain.add(self.day, "Pay", a.address, p.address, producer_amt, f"#{a.id} producer settlement")
            self.producer_paid[a.producer_key] = self.producer_paid.get(a.producer_key, 0) + producer_amt
            self.external_redeemed += producer_amt
        if ops_amt:
            self.accounts["operations"] += ops_amt
            self.chain.add(self.day, "Pay", a.address, self.OPS, ops_amt, f"#{a.id} logistics & handling")
        if fee_amt:
            self.accounts["fee"] += fee_amt
            self.chain.add(self.day, "Fee", a.address, self.FEE, fee_amt, f"#{a.id} service fee ({a.fee_bps/100:.1f}%, capped)")
        if reserve_amt:
            self.accounts["reserve"] += reserve_amt
            self.chain.add(self.day, "Reserve", a.address, self.RESERVE, reserve_amt, f"#{a.id} cooperative reserve")
        refunds = self._pro_rata_refund(a, refund_pool, "refund (rejected / unpaid share)")
        # bond back to producer
        self.chain.add(self.day, "BondReturn", a.address, p.address, a.bond, "bond returned")
        self.external_redeemed += a.bond
        a.escrow = 0
        # member spend & savings tracking (only for paid share)
        for m, u in a.commitments.items():
            share_units = u * (pay_units_x10k / 10_000) / a.units_total if a.units_total else 0
            rec = self.member_spend.setdefault(m, {}).setdefault(a.id, {"paid": 0, "retail": 0, "units": 0})
            rec["paid"] += round(share_units * a.gross_price)
            rec["retail"] += round(share_units * a.retail_ref)
            rec["units"] += share_units
        a.state = "Settled"
        a.settlement = {"producer": producer_amt, "ops": ops_amt, "fee": fee_amt, "reserve": reserve_amt,
                        "refunds": refunds, "day": self.day}
        self.notify(f"{a.product} settled — {eur(producer_amt)} to {p.name}, {eur(refunds)} refunded", "settled")

    def _pro_rata_refund(self, a: Agreement, pool: int, memo: str) -> int:
        if pool <= 0:
            return 0
        total = a.units_committed
        members = sorted(a.commitments.items())
        paid = 0
        for i, (m, u) in enumerate(members):
            amt = pool - paid if i == len(members) - 1 else pool * u // total
            if amt:
                self.balances[m] += amt
                paid += amt
        self.chain.add(self.day, "Refund", a.address, self.VAULT, pool, f"#{a.id} {memo} → {len(members)} members")
        return pool

    def expire_or_default(self, aid: int):
        a = self._agreement(aid)
        if a.state == "Open" and self.day > a.funding_deadline:
            self._pro_rata_refund(a, a.escrow, "funding threshold missed — full refund")
            self.chain.add(self.day, "BondReturn", a.address, self.producers[a.producer_key].address, a.bond, "bond returned")
            self.external_redeemed += a.bond
            a.escrow = 0
            a.state = "Expired"
            self.notify(f"{a.product} lot expired — every commitment refunded automatically", "expired")
        elif a.state == "Funded" and self.day > a.delivery_deadline:
            self._pro_rata_refund(a, a.escrow, "supplier default — full refund")
            self.accounts["reserve"] += a.bond
            self.chain.add(self.day, "Slash", a.address, self.RESERVE, a.bond, "bond slashed to reserve")
            a.escrow = 0
            a.state = "Defaulted"
            self.notify(f"{a.product} not delivered — members refunded, bond slashed", "default")
        else:
            raise ContractError("Nothing to expire: deadline not passed or wrong state")

    # ---------------- governance
    def propose(self, member: str, title: str, kind: str, target: str, value, effect_note: str = "") -> Proposal:
        if member not in self.members:
            raise ContractError("Only members can propose")
        if kind == "set_param":
            if target not in self.params:
                raise ContractError("Unknown parameter")
            if target == "fee_bps" and int(value) > FEE_CAP_BPS:
                raise ContractError(f"Fee can never exceed the hard cap of {FEE_CAP_BPS/100:.0f}%")
            if int(value) < 0:
                raise ContractError("Value must be non-negative")
        if kind == "approve_producer" and target not in self.producers:
            raise ContractError("Unknown producer")
        pid = len(self.proposals) + 1
        pr = Proposal(pid, title, kind, target, value, member, self.day, self.day + 3, effect_note=effect_note)
        self.proposals[pid] = pr
        self.chain.add(self.day, "Propose", self.member_addr(member), self.GOV, 0, f"P{pid}: {title}")
        self.notify(f"New proposal P{pid}: {title}", "proposal")
        return pr

    def vote(self, member: str, pid: int, support: bool):
        pr = self.proposals[pid]
        if pr.status != "Active" or self.day > pr.vote_end:
            raise ContractError("Voting is closed")
        if member not in self.members:
            raise ContractError("Only members can vote")
        if member in pr.votes:
            raise ContractError("One member, one vote — already voted")
        pr.votes[member] = support
        self.chain.add(self.day, "Vote", self.member_addr(member), self.GOV, 0, f"P{pid} {'for' if support else 'against'}")

    def _close_vote(self, pr: Proposal):
        yes, no = pr.tally()
        quorum = len(self.members) * self.params["quorum_bps"] // 10_000
        if len(pr.votes) >= quorum and yes > no:
            pr.status = "Queued"
            pr.eta = self.day + self.params["timelock_days"]
            self.chain.add(self.day, "Queue", self.GOV, self.GOV, 0, f"P{pr.id} passed · executes day {pr.eta}")
            self.notify(f"P{pr.id} passed — queued behind a {self.params['timelock_days']}-day timelock", "proposal")
        else:
            pr.status = "Defeated"
            why = "quorum not met" if len(pr.votes) < quorum else "majority against"
            self.chain.add(self.day, "Defeat", self.GOV, self.GOV, 0, f"P{pr.id} defeated ({why})")
            self.notify(f"P{pr.id} defeated — {why}", "proposal")

    def execute(self, pid: int):
        pr = self.proposals[pid]
        if pr.status != "Queued":
            raise ContractError("Proposal is not queued")
        if self.day < pr.eta:
            raise ContractError(f"Timelock: executable from day {pr.eta}")
        if pr.kind == "set_param":
            self.params[pr.target] = int(pr.value)
        elif pr.kind == "approve_producer":
            self.producers[pr.target].approved = True
        pr.status = "Executed"
        self.chain.add(self.day, "Execute", self.GOV, self.VAULT, 0, f"P{pid}: {pr.target} → {pr.value}")
        self.notify(f"P{pid} executed: {pr.title}", "proposal")

    # ---------------- time
    def advance_day(self, simulate_members: bool = True):
        self.day += 1
        self.chain.add(self.day, "Block", self.GOV, self.GOV, 0, f"day {self.day}")
        if simulate_members:
            self._simulate_members()
        for pr in self.proposals.values():
            if pr.status == "Active" and self.day > pr.vote_end:
                self._close_vote(pr)
        for a in list(self.agreements.values()):
            if (a.state == "Open" and self.day > a.funding_deadline) or (a.state == "Funded" and self.day > a.delivery_deadline):
                self.expire_or_default(a.id)

    def _simulate_members(self):
        """Other households keep ordering and voting while time passes."""
        others = [m for m in self.members if m != self.ME]
        for a in self.agreements.values():
            if a.state != "Open":
                continue
            left = a.units_total - a.units_committed
            want = int(a.units_total * self.rng.uniform(0.18, 0.34))
            for _ in range(min(left, want)):
                able = [m for m in others if self.balances[m] >= a.gross_price]
                if not able or a.state != "Open":
                    break
                m = self.rng.choice(able)
                if True:
                    try:
                        self.commit(m, a.id, 1)
                    except ContractError:
                        pass
        for pr in self.proposals.values():
            if pr.status != "Active":
                continue
            lean = 0.62 if pr.effect_note != "contested" else 0.48
            for m in self.rng.sample(others, k=max(1, len(others) // 7)):
                if m not in pr.votes:
                    pr.votes[m] = self.rng.random() < lean

    # ---------------- reads
    def _agreement(self, aid: int) -> Agreement:
        if aid not in self.agreements:
            raise ContractError("Unknown agreement")
        return self.agreements[aid]

    def totals(self) -> dict:
        escrow = sum(a.escrow for a in self.agreements.values())
        free = sum(self.balances.values())
        paid = sum(self.producer_paid.values())
        refunds = sum((a.settlement or {}).get("refunds", 0) for a in self.agreements.values())
        return {"free": free, "escrow": escrow, "fee": self.accounts["fee"], "reserve": self.accounts["reserve"],
                "ops": self.accounts["operations"], "producers": paid, "refunds": refunds,
                "deposits": sum(self.deposited.values()), "members": len(self.members)}

    def check_invariants(self) -> List[tuple]:
        """Conservation of money + per-agreement rules. Returns list of (name, ok, detail)."""
        out = []
        escrow_bonds = sum(a.bond for a in self.agreements.values() if a.state in ("Open", "Funded", "Delivered", "Challenged"))
        held = sum(self.balances.values()) + sum(a.escrow for a in self.agreements.values()) + escrow_bonds \
            + sum(self.accounts.values())
        net_in = self.external_minted - self.external_redeemed
        out.append(("Conservation: every euro is somewhere the rules allow", held == net_in,
                    f"held {eur(held)} = minted − redeemed {eur(net_in)}"))
        bad = [a.id for a in self.agreements.values() if a.state in ("Open", "Funded") and a.escrow != a.units_committed * a.gross_price]
        out.append(("Escrow equals committed units × price", not bad, "all lots match" if not bad else f"mismatch in {bad}"))
        over = [a.id for a in self.agreements.values() if a.units_committed > a.units_total]
        out.append(("No lot is over-committed", not over, "ok" if not over else str(over)))
        neg = [m for m, b in self.balances.items() if b < 0]
        out.append(("No negative balances", not neg, "ok" if not neg else str(neg)))
        out.append(("Fee never above hard cap", self.params["fee_bps"] <= FEE_CAP_BPS, f"{self.params['fee_bps']/100:.1f}% ≤ {FEE_CAP_BPS/100:.0f}%"))
        ok, at = self.chain.verify()
        out.append(("Ledger hash chain intact", ok, f"{len(self.chain.txs)} transactions" if ok else f"broken at tx {at}"))
        return out


def member_tag(m: str) -> str:
    return "member " + addr("member:" + m)[:8]


# ----------------------------------------------------------------------------- demo world

PRODUCERS = [
    Producer("thomas", "Thomas M.", "Les Jardins du Caux", "Pays de Caux", 14, "2023",
             "Market gardener growing six tomato varieties, leeks and squash. Moved to pre-agreed volumes in spring.", "#E5533D"),
    Producer("hetres", "Ferme des Hêtres", "Ferme des Hêtres", "Yvetot", 62, "2024",
             "Family potato and onion farm, third generation. Sells most of its crop through a regional co-op.", "#C9A56B"),
    Producer("verger", "Verger du Caux", "Verger du Caux", "Bolbec", 21, "2024",
             "Orchard with 14 apple varieties and pears. Presses its own juice in winter.", "#7FB84A"),
    Producer("plaine", "Co-op de la Plaine", "Coopérative de la Plaine", "Évreux", 480, "2025",
             "Grain and pulse cooperative of 31 farms: lentils, flour, split peas.", "#B58E52"),
    Producer("laiterie", "Laiterie Bray", "Laiterie du Pays de Bray", "Forges-les-Eaux", 95, "2025",
             "Small dairy making yoghurt, butter and fromage blanc from its own herd.", "#86C7A2", approved=False),
]

CATALOGUE = [  # producer, product, emoji, category, unit, units, producer price, retail ref
    ("hetres", "Potatoes", "🥔", "Vegetables", "5 kg bag", 1000, 300, 640),
    ("thomas", "Tomatoes", "🍅", "Vegetables", "2 kg crate", 400, 520, 700),
    ("verger", "Apples", "🍎", "Fruit", "3 kg bag", 400, 390, 660),
    ("plaine", "Green lentils", "🫘", "Staples", "2 kg bag", 300, 420, 680),
    ("thomas", "Leeks", "🥬", "Vegetables", "1 kg bunch", 300, 160, 290),
    ("plaine", "T65 flour", "🌾", "Staples", "2 kg bag", 250, 190, 330),
]


def demo_pool(n_members: int = 240) -> Pool:
    p = Pool()
    for pr in PRODUCERS:
        p.add_producer(Producer(**{k: getattr(pr, k) for k in pr.__dataclass_fields__}))
    p.join(Pool.ME)
    p.deposit(Pool.ME, 10_000)
    for i in range(1, n_members):
        m = f"household-{i:04d}"
        p.join(m)
        p.deposit(m, p.rng.choice([6_000, 8_000, 10_000, 10_000, 12_000, 15_000]))

    # A settled history so the treasury, savings and producer records are populated.
    hist = p.create_offer("hetres", "Onions", "🧅", "Vegetables", "3 kg bag", 200, 270, 450, 2, 6)
    p.commit(Pool.ME, hist.id, 2)
    _fill(p, hist)
    p.advance_day(False)
    p.hub_attest(hist.id, 196, "4 bags soft, rejected", True)
    p.carrier_attest(hist.id)
    for _ in range(3):
        p.advance_day(False)
    p.settle(hist.id)

    hist2 = p.create_offer("verger", "Pears", "🍐", "Fruit", "2 kg bag", 150, 330, 560, 2, 6)
    p.commit(Pool.ME, hist2.id, 1)
    _fill(p, hist2)
    p.advance_day(False)
    p.hub_attest(hist2.id, 150, "All good, 4°C", True)
    p.carrier_attest(hist2.id)
    for _ in range(3):
        p.advance_day(False)
    p.settle(hist2.id)

    # Live market
    for row in CATALOGUE:
        a = p.create_offer(*row)
        target = {"Potatoes": 0.72, "Tomatoes": 0.55, "Apples": 0.81, "Green lentils": 0.41, "Leeks": 0.3, "T65 flour": 0.62}[a.product]
        _fill(p, a, target)
    # One funded lot awaiting delivery, for the hub role
    funded = p.agreements[next(a.id for a in p.agreements.values() if a.product == "Apples")]
    _fill(p, funded)
    # Governance
    pr = p.propose("household-0007", "Pay vegetable producers a 3% fair-price premium", "set_param", "premium_bps", 300,
                   "Each 1% premium costs members ≈ 0.9 points of saving")
    for m in p.rng.sample(p.members[1:], 70):
        pr.votes[m] = p.rng.random() < 0.6
    p.propose("household-0042", "Approve Laiterie Bray as a dairy supplier", "approve_producer", "laiterie", True,
              "Adds yoghurt, butter and fromage blanc to the market")
    p.notifications = p.notifications[:8]
    return p


def _fill(p: Pool, a: Agreement, target: float = 1.0):
    others = [m for m in p.members if m != Pool.ME]
    goal = int(a.units_total * target)
    while a.units_committed < goal and a.state == "Open":
        m = p.rng.choice(others)
        u = min(p.rng.choice([1, 1, 2, 3]), goal - a.units_committed)
        if p.balances[m] >= u * a.gross_price:
            p.commit(m, a.id, u)


# ----------------------------------------------------------------------------- economics (white paper model)

def net_saving(discount: float, logistics: float, other: float = 13.0, premium: float = 0.0) -> float:
    """Net member saving vs retail. discount: gross sourcing discount (0-1). logistics/other: € per €100."""
    food = 100 - logistics - other
    r = (1 - discount) * (1 + premium)
    return 1 - 100 * r / food
