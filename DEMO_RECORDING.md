# DEMO_RECORDING.md — target 2 minutes (hackathon requires 1–5 min video)

## FASTEST PATH (one command, already verified)
```bash
bash record_demo.sh
```
This prints the entire story in ~10 seconds: metrics table, 14/14 tests, REAL testnet
contract address, explorer links, and LIVE RPC proof (code bytes + TX1 status/gas/block).
Record your screen while running it once, twice if you want the numbers to settle.

To capture a text recording without ffmpeg/asciinema (neither is installed here):
```bash
script -q -c 'bash record_demo.sh' out/demo.cast
```
For a video: QuickTime Player -> New Screen Recording (macOS) or
`ffmpeg -f x11grab -framerate 15 -i :0.0 -t 120 -c:v libx264 demo.mp4` (Linux).

## What to show (in order)
1. **0:00–0:20** — `bash record_demo.sh` opening; metrics table: dangerous trades 5 -> 0, 14/14 tests.
2. **0:20–0:50** — REAL contract `0x6c4FfA699dAFe05BFE24C927763ED8c5506B05cd` and explorer tx links.
3. **0:50–1:20** — `[5/5] Live RPC proof`: code bytes 8044, TX1 status 0x1, gas 202697.
4. **1:20–1:50** — explain the 5 on-chain guardrails (max trade, slippage, loss breaker,
   session key, receipt) and the optional HSKSwap-compatible interface.
5. **1:50–2:00** — `git log --oneline -1` and the public repo URL.

## Before uploading
- [ ] Video 1–5 min, result visible.
- [ ] No private key visible (burner key lives OUTSIDE the repo).
- [ ] `demo.mp4` in repo root or linked from the DoraHacks submission.
