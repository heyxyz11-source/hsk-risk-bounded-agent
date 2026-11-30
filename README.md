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

## ✅ REAL HSK Testnet deployment (Chain ID 133) — 2026-11-30
Verified on-chain via RPC and explorer (HTTP 200):

| Item | Value |
|---|---|
| Contract | `0x6c4FfA699dAFe05BFE24C927763ED8c5506B05cd` ([explorer](https://testnet-explorer.hskchain.net/address/0x6c4FfA699dAFe05BFE24C927763ED8c5506B05cd)) — 8044 bytes of code |
| Deploy tx | `0x1a64f1494080e7404ece559e2695e9e36850b31dda11ac1b39321719669348c9` ([explorer](https://testnet-explorer.hskchain.net/tx/0x1a64f1494080e7404ece559e2695e9e36850b31dda11ac1b39321719669348c9)) — status 1 |
| TX1 valid | `0xbb9e9c0d8c0be05279e7e15c16f605857d640d8cd631e4f8a01fca5933b7190b` ([explorer](https://testnet-explorer.hskchain.net/tx/0xbb9e9c0d8c0be05279e7e15c16f605857d640d8cd631e4f8a01fca5933b7190b)) — status 1, gas 202697, event `TradeExecuted`, receipt on-chain |
| TX2 dangerous | reverted on-chain by `SlippageTooHigh` guardrail (no funds lost) |
| Circuit breaker | reverted on-chain by `LossLimitHit` with audit events |

## Local HSK-compatible chain (chainId 133) reproducible rehearsal
Run: `npx hardhat run scripts/deploy-and-test.js` (hardhat in-process EVM, chainId 133).

| Item | Value |
|---|---|
| Contract | `0x5FbDB2315678afecb367f032d93F642f64180aa3` |
| Deploy tx | `0x0f488874a27f82c88ac15a774da5ab162aa573d804695fed79997d44c8c552c7` |
| TX1 valid | `0x736eb59505d6aa912ea2847dbb573f009e47067641e27b793b467e3260db9141` — status 1, gas 202697, event `TradeExecuted`, receipt stored on-chain |
| TX2 dangerous | reverted on-chain with `SlippageTooHigh(80, 50)` — guardrail enforced by EVM |
| Circuit breaker | reverted with `LossLimitHit(0.3 HSK, 0.25 HSK)` — audit events emitted |

Explorer for the real HSK testnet (once funded): https://testnet-explorer.hskchain.net
Burner address to fund: `0xe942716E673984119AFa4252767b7A1662264C53` (key stored outside Git).
One-command switch: `HSK_PRIVATE_KEY=<key> npx hardhat run scripts/deploy-and-test.js --network hskTestnet`

## Optional HSKSwap adapter (bonus, modular)
`contracts/interfaces/IUniswapV2Router.sol` declares `swapExactTokensForTokens` and
`getAmountsOut` — compatible with UniswapV2-style routers including HSKSwap.
Importing it does NOT change the deterministic core or add any dependency.

## Honest limits
- On-chain demo runs on Hardhat local EVM with HSK's chainId 133; a real HSK testnet
  run is pending faucet funding (faucet requires human reCAPTCHA from this network).
- The price feed is a seeded synthetic walk, not real market data — determinism over realism.
- HSKSwap router calls are not broadcast; only the interface/adapter is provided.
- Profitability is explicitly not a judging criterion; we optimize for safety and measurability.

## Network facts (for Day 2/3)
- Testnet: chain 133, RPC https://testnet.hsk.xyz, faucet https://faucet.hsk.xyz/
- Mainnet: chain 177, RPC https://mainnet.hsk.xyz, explorer https://hsk.blockscout.com/
- Gas floor 500 gwei; full deploy ~0.15 HSK (~$0.01 at HSK ~$0.08).
