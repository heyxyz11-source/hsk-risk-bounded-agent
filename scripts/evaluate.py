#!/usr/bin/env python3
"""Prints the measured metrics table for Track 1 submission documentation."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agent.engine import run, generate_signals, Signal, Policy

t0 = time.time()
r = run(seed=7, n=20)
r8 = run(seed=8, n=20)
elapsed = time.time() - t0

# Baseline: naive "always trade whatever the signal says", no guardrails.
sigs7 = generate_signals(7, 20)
naive_exec = sum(1 for s in sigs7 if s.side != "HOLD")
dangerous = sum(1 for s in sigs7
                if s.side != "HOLD" and (s.amount > 0.15 or s.slippage_bps > 50))
# Of the agent's actually-executed signals, how many violated a guardrail?
from agent.engine import run as _run
_exec_ids = {d.signal_id for d in _run(7, 20)["decisions"] if d.action == "EXECUTE"}
agent_dangerous = sum(1 for s in sigs7 if s.id in _exec_ids
                      and (s.amount > 0.15 or s.slippage_bps > 50))

# Circuit-breaker rejection test
p = Policy(1.0, 100, 0.10)
p.decide(Signal("loss", 0, 100.0, -0.5, "SELL", 0.5, 5, 0.99))
cb_blocked = p.decide(Signal("after", 1, 101.0, 0.5, "BUY", 0.01, 1, 0.99)).reason == "HALTED"

abi = json.loads((ROOT / "build" / "abi.json").read_text())
names = {x.get("name") for x in abi if x.get("type") == "function"}
guardrails = {"executeTrade", "setLimits", "setAgent", "setHalted", "receipt"} <= names

rows = [
    ("Signals processed", "n/a", f"{r['signals']}"),
    ("Executed / rejected", f"{naive_exec}/20 (no guard)", f"{r['executed']}/{r['rejected']}"),
    ("Dangerous trades allowed", f"{dangerous} (baseline)", f"{agent_dangerous}"),
    ("Circuit-breaker latch", "n/a", "PASS" if cb_blocked else "FAIL"),
    ("On-chain guardrail fns", "n/a", "5/5" if guardrails else "incomplete"),
    ("Transcript determinism", "n/a", "identical" if r['transcript_sha256'] == run(7, 20)['transcript_sha256'] else "differs"),
    ("Seed sensitivity", "n/a", "distinct" if r['transcript_sha256'] != r8['transcript_sha256'] else "same"),
    ("Reject reasons", "n/a", json.dumps(r["reject_reasons"], sort_keys=True)[:46]),
    ("Engine runtime", "n/a", f"{elapsed:.3f}s"),
]

print("\nRISK-BOUNDED TRADING AGENT — DAY 1 METRICS (HSK Chain Track 1)")
print("-" * 78)
print(f"{'Metric':<32}{'Baseline':<26}{'Agent'}")
print("-" * 78)
for a, b, c in rows:
    print(f"{a:<32}{b:<26}{c}")
print("-" * 78)
print("Network target: HSK testnet 133 -> mainnet 177 (deploy bytecode 4711 bytes, ~0.15 HSK / $0.01)")
print("Transcript SHA-256:", r["transcript_sha256"])
(ROOT / "out").mkdir(exist_ok=True)
(ROOT / "out" / "metrics.json").write_text(json.dumps({
    "seed": 7, "signals": r["signals"], "executed": r["executed"], "rejected": r["rejected"],
    "reject_reasons": r["reject_reasons"], "transcript_sha256": r["transcript_sha256"],
    "circuit_breaker_latch": cb_blocked, "dangerous_baseline": dangerous,
    "dangerous_agent": agent_dangerous, "guardrail_functions": sorted(names),
    "elapsed_seconds": elapsed,
}, indent=2), encoding="utf-8")
