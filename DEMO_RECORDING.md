# DEMO_RECORDING.md — target 2–3 minutes (hackathon requires 1–5 min video)

The demo must show the agent running and its result. Everything below is local,
deterministic, and needs no API key. Record with QuickTime (macOS) or ffmpeg (Linux).

## Shot list (~150 seconds)
1. **0:00–0:20** — `bash run_demo.sh`. Show the offline metrics table:
   dangerous trades baseline 5 -> agent 0; 14/14 tests; circuit breaker PASS.
2. **0:20–0:55** — `npx hardhat run scripts/deploy-and-test.js` on the local HSK-compatible
   chain (chainId 133). Show, one by one:
   - `CONTRACT=` address and `DEPLOY_TX=` hash
   - `TX1_VALID=... TX1_STATUS=1 ... EVENTS=TradeExecuted` (real on-chain receipt)
   - `TX2_DANGER=... TX2_STATUS=REVERTED ... SlippageTooHigh(80, 50)`
   - `CIRCUIT_BREAKER ... LossLimitHit(...)`
3. **0:55–1:20** — `cat out/onchain-hardhat.json` (tx hashes, contract, gas, receipt).
4. **1:20–1:45** — `cat out/metrics.json` and `head -5 README.md`.
5. **1:45–2:15** — explain in one line each: max trade size, slippage cap,
   daily-loss breaker, session-key agent, optional HSKSwap adapter (`interfaces/IUniswapV2Router.sol`).
6. **2:15–2:30** — show `git log --oneline -1` (clean, reproducible commit).

## Recorders
- macOS: QuickTime Player -> New Screen Recording -> select terminal -> Save as `demo.mp4`.
- Linux (ffmpeg): `ffmpeg -f x11grab -framerate 15 -i :0.0 -t 150 -c:v libx264 -preset ultrafast -pix_fmt yuv420p demo.mp4`
- No recorder: `script -q demo.typescript bash -c 'bash run_demo.sh; npx hardhat run scripts/deploy-and-test.js'`

## Before uploading
- [ ] Video 1–5 min, result visible.
- [ ] No private key or secret visible (the burner key is stored OUTSIDE this repo).
- [ ] `demo.mp4` in repo root or linked from the submission PR.

## Notes for judges
The on-chain run uses Hardhat's in-process EVM with chainId 133 (same as HSK testnet).
A real HSK testnet run is a one-command switch once the burner wallet is funded:
```
HSK_PRIVATE_KEY=<funded burner key> npx hardhat run scripts/deploy-and-test.js --network hskTestnet
```
The faucet requires human reCAPTCHA, so the operator will fund the burner address
`0xe942716E673984119AFa4252767b7A1662264C53` independently; no key is committed here.
