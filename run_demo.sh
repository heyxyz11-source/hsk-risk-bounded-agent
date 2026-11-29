#!/usr/bin/env bash
# One-command offline build, test, and metrics for the HSK Track 1 submission.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build out

if [ ! -d node_modules/solc ] || [ ! -d node_modules/ethers ]; then
  npm install --no-audit --no-fund --silent
fi

node scripts/build.js
python3 tests/test_contract.py
python3 scripts/evaluate.py
echo "== Artifacts: build/abi.json, build/bytecode.txt, out/metrics.json =="
