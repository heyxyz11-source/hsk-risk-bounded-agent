# Risk-Bounded Autonomous Trading Agent — HSK Chain Horizon Hackathon (Track 1)

## Track 1 requirement check (verified 2026-11-29, 5 minutes)
Verbatim: *"Build an AI agent for automated trading on a decentralized exchange **such as** HSKSwap. The agent should monitor markets, analyze on-chain data, identify signals and execute orders autonomously... with strict risk controls and stop-loss rules."*
- **No mandatory DEX/SDK gate.** "such as HSKSwap" is an example; zero occurrences of
  "must"/"required" tying Track 1 to a specific protocol. Own contract + own router is allowed.
- "Using the officially recommended products and frameworks earns **bonus points**" — incentive, not a gate.
- Q28: "Profitability will not be a judging criterion; the primary focus will be on functionality."
- Q6: simple core functions at initial phase are acceptable.
- Prize claim still needs HSK mainnet deploy; submission itself may be testnet (Q18).
=> No HSP-style blocker. We build on testnet (chain 133) and deploy mainnet (177) at demo stage.

## What this is
One lean Solidity risk-guardrail vault + a deterministic off-chain Python agent.
The agent produces a seeded, reproducible signal series and a policy engine that
enforces the same limits as the contract. Every rejected signal is logged, every
executed trade is receipt-audited. No API key, no LLM, no network needed for the demo.

## Architecture
- `contracts/AgentVault.sol` — owner + authorized session-key agent, max trade size,
  slippage cap, daily-loss circuit breaker, replay-protected `signalId`, on-chain
  `TradeReceipt` with `receiptHash`, `dispute`-style halt + withdraw. Custom errors, CEI.
- `agent/engine.py` — `Signal`, `Policy`, seeded `generate_signals`, `run()`.
  Rejects WEAK_SIGNAL, MAX_TRADE_SIZE, SLIPPAGE_CAP, LOW_CONFIDENCE, DAILY_LOSS_CIRCUIT_BREAKER.
- `scripts/build.js` — solc-js compile -> `build/abi.json`, `build/bytecode.txt`.
- `tests/test_contract.py` — 14 checks (compile, ABI, determinism, guardrails, circuit breaker).
- `scripts/evaluate.py` — printed metrics table + `out/metrics.json`.
- `run_demo.sh` — one command: install deps if needed, compile, test, evaluate.

## Quick start
```bash
cd /root/security/out/hsk-hackathon/trading-agent
bash run_demo.sh
```
Requires node (solc/ethers) and python3. Offline after first `npm install`.

## Day-1 measured result
```
Signals processed               20
Executed / rejected             baseline 7/20 (no guard) -> agent 2/18
Dangerous trades allowed        baseline 5 -> agent 0
Circuit-breaker latch           PASS
On-chain guardrail functions    5/5
Transcript determinism          identical (same seed), distinct (different seed)
Engine runtime                  0.001s
Deploy bytecode                 4711 bytes (~0.15 HSK / $0.01 on mainnet)
```
Tests: **14 passed / 0 failed**.

## Honest limits
- Dry-run only: no live DEX orders, no mainnet/testnet transaction yet (Day 2/3 work).
- The price feed is a seeded synthetic walk, not real market data — determinism over realism.
- HSKSwap integration is optional (bonus), not implemented in Day 1.
- Profitability is explicitly not a judging criterion; we optimize for safety and measurability.

## Network facts (for Day 2/3)
- Testnet: chain 133, RPC https://testnet.hsk.xyz, faucet https://faucet.hsk.xyz/
- Mainnet: chain 177, RPC https://mainnet.hsk.xyz, explorer https://hsk.blockscout.com/
- Gas floor 500 gwei; full deploy ~0.15 HSK (~$0.01 at HSK ~$0.08).
