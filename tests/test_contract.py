"""Day-1 tests: contract compile + deterministic policy + circuit-breaker rejection."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.engine import Signal, Policy, run, generate_signals

ROOT = Path(__file__).resolve().parents[1]
passed = failed = 0


def check(name: str, cond: bool) -> None:
    global passed, failed
    if cond:
        passed += 1
        print(f"  PASS {name}")
    else:
        failed += 1
        print(f"  FAIL {name}")


print("=== A. Contract compile ===")
r = subprocess.run(["node", "scripts/build.js"], cwd=ROOT, capture_output=True, text=True)
check("solc compiles AgentVault.sol", "OK:" in r.stdout and r.returncode == 0)
abi = json.loads((ROOT / "build" / "abi.json").read_text())
names = {x.get("name") for x in abi if x.get("type") == "function"}
check("has executeTrade", "executeTrade" in names)
check("has setLimits / setAgent / setHalted", {"setLimits", "setAgent", "setHalted"} <= names)
check("has receipt view", "receipt" in names)
bytecode = (ROOT / "build" / "bytecode.txt").read_text().strip()
check("deploy bytecode < 24KB (EIP-170)", len(bytecode) // 2 < 24576)

print("=== B. Determinism ===")
a = run(seed=7, n=20)
b = run(seed=7, n=20)
check("same seed -> identical transcript hash", a["transcript_sha256"] == b["transcript_sha256"])
check("different seed -> different hash", a["transcript_sha256"] != run(seed=8, n=20)["transcript_sha256"])

print("=== C. Guardrail rejections ===")
sigs = generate_signals(7, 20)
p = Policy(max_trade=0.15, max_slippage_bps=50, daily_loss_limit=0.25)
reasons = [p.decide(s).reason for s in sigs]
check("oversized trade rejected", "MAX_TRADE_SIZE" in reasons)
check("excess slippage rejected", "SLIPPAGE_CAP" in reasons)
check("weak signal rejected", "WEAK_SIGNAL" in reasons)
check("no dangerous trade executed", all(
    not (s.amount > 0.15 or s.slippage_bps > 50)
    for s, d in zip(sigs, [p.decide(x) for x in sigs]) if d.action == "EXECUTE"))

print("=== D. Circuit breaker (daily loss) ===")
p2 = Policy(max_trade=1.0, max_slippage_bps=100, daily_loss_limit=0.10)
bad = Signal("bad-1", 0, 100.0, -0.5, "SELL", 0.5, 5, 0.99)
# a 0.5 HSK position dropping 50% = 0.25 HSK loss > 0.10 daily limit
d = p2.decide(bad)
check("loss-limit signal rejected", d.action == "REJECT")
check("circuit breaker latched", p2.halted is True)
check("subsequent good signal blocked", p2.decide(
    Signal("good-1", 1, 101.0, 0.5, "BUY", 0.01, 1, 0.99)).reason == "HALTED")

print(f"\nRESULT: {passed} passed / {failed} failed")
raise SystemExit(1 if failed else 0)
