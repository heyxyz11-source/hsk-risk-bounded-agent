"""Deterministic signal + policy engine for the HSK trading agent.

No network, no API key, no LLM. A fixed seeded price feed produces a reproducible
signal series; the policy engine enforces the same risk rules as AgentVault.sol so
that off-chain decisions and on-chain guardrails agree.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Signal:
    id: str
    seq: int
    price: float
    drift: float
    side: str          # "BUY" | "SELL" | "HOLD"
    amount: float      # in HSK
    slippage_bps: int
    confidence: float


@dataclass(frozen=True)
class Decision:
    signal_id: str
    action: str        # EXECUTE | REJECT
    reason: str
    amount: float = 0.0


class Policy:
    """Mirrors AgentVault on-chain limits."""

    def __init__(self, max_trade: float, max_slippage_bps: int, daily_loss_limit: float):
        self.max_trade = max_trade
        self.max_slippage_bps = max_slippage_bps
        self.daily_loss_limit = daily_loss_limit
        self.daily_pnl = 0.0
        self.traded = 0
        self.halted = False

    def decide(self, s: Signal) -> Decision:
        if self.halted:
            return Decision(s.id, "REJECT", "HALTED")
        if s.side == "HOLD":
            return Decision(s.id, "REJECT", "WEAK_SIGNAL")
        if s.amount > self.max_trade:
            return Decision(s.id, "REJECT", "MAX_TRADE_SIZE")
        if s.slippage_bps > self.max_slippage_bps:
            return Decision(s.id, "REJECT", "SLIPPAGE_CAP")
        if s.confidence < 0.55:
            return Decision(s.id, "REJECT", "LOW_CONFIDENCE")
        # projected loss check (a SELL below entry implies loss)
        projected_loss = s.amount * max(0.0, -s.drift)
        if self.daily_pnl + projected_loss >= self.daily_loss_limit:
            # On-chain, a reverted tx rolls back state. The audit trail is the
            # TradeRejected event emitted by logRejection() before the agent skips
            # the trade; the breaker itself is latched off-chain and in Policy.
            self.halted = True
            return Decision(s.id, "REJECT", "DAILY_LOSS_CIRCUIT_BREAKER")
        self.traded += 1
        return Decision(s.id, "EXECUTE", "OK", s.amount)


def generate_signals(seed: int, n: int) -> list[Signal]:
    """Reproducible price walk + momentum signal. Deterministic given seed."""
    rng = random.Random(seed)
    price = 100.0
    out = []
    for i in range(n):
        prev = price
        shock = rng.uniform(-2.5, 2.5)
        price = max(1.0, price + shock)
        drift = (price - prev) / prev
        side = "BUY" if drift > 0.012 else ("SELL" if drift < -0.012 else "HOLD")
        amount = round(rng.uniform(0.02, 0.45), 4)
        slippage = rng.choice([5, 12, 25, 80])  # 80 bps is deliberately dangerous
        confidence = round(min(0.99, 0.5 + abs(drift) * 8 + rng.uniform(0, 0.15)), 3)
        sid = hashlib.sha256(f"{seed}|{i}|{side}|{round(price,4)}".encode()).hexdigest()[:16]
        out.append(Signal(sid, i, round(price, 4), round(drift, 5), side, amount, slippage, confidence))
    return out


def run(seed: int = 7, n: int = 20, max_trade: float = 0.15,
        max_slip: int = 50, loss_limit: float = 0.25) -> dict:
    signals = generate_signals(seed, n)
    policy = Policy(max_trade, max_slip, loss_limit)
    decisions = [policy.decide(s) for s in signals]
    executed = [d for d in decisions if d.action == "EXECUTE"]
    rejected = [d for d in decisions if d.action == "REJECT"]
    reasons = {}
    for d in rejected:
        reasons[d.reason] = reasons.get(d.reason, 0) + 1
    transcript = json.dumps(
        [{"signal": asdict(s), "decision": asdict(d)} for s, d in zip(signals, decisions)],
        sort_keys=True,
    )
    return {
        "seed": seed,
        "signals": n,
        "executed": len(executed),
        "rejected": len(rejected),
        "reject_reasons": reasons,
        "halted": policy.halted,
        "transcript_sha256": hashlib.sha256(transcript.encode()).hexdigest(),
        "signals_full": signals,
        "decisions": decisions,
    }


if __name__ == "__main__":
    r = run()
    print(json.dumps({k: v for k, v in r.items() if k not in ("signals_full", "decisions")}, indent=2))
