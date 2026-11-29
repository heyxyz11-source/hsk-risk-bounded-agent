// Deploy AgentVault + run two REAL on-chain transactions on the local Hardhat chain.
// TX1 (valid):   executeTrade with safe params -> TradeExecuted event + stored receipt.
// TX2 (danger):  executeTrade with slippage > cap -> on-chain revert (guardrail).
// Works against `hardhat` (in-process) or `hskTestnet` / `hskMainnet` via env vars.
const hre = require("hardhat");

async function main() {
  const network = hre.network.name;
  const [owner] = await hre.ethers.getSigners();
  const agent = owner; // session key = owner for local demo
  console.log(`network=${network} chainId=${(await hre.ethers.provider.getNetwork()).chainId}`);
  console.log(`deployer=${owner.address}`);

  const MAX_TRADE = hre.ethers.parseEther("0.15");
  const MAX_SLIP = 50n;             // 0.50%
  const DAILY_LOSS = hre.ethers.parseEther("0.25");
  const Factory = await hre.ethers.getContractFactory("AgentVault");
  const vault = await Factory.deploy(MAX_TRADE, MAX_SLIP, DAILY_LOSS);
  await vault.waitForDeployment();
  const addr = await vault.getAddress();
  console.log(`CONTRACT=${addr}`);
  console.log(`DEPLOY_TX=${vault.deploymentTransaction().hash}`);

  const signal = hre.ethers.id("demo-safe-signal-1");
  const tokenIn = hre.ethers.ZeroAddress;   // native placeholder (no DEX dependency)
  const tokenOut = hre.ethers.ZeroAddress;

  // --- TX1: valid trade -> receipt ---
  const tx1 = await vault.executeTrade(
    signal, tokenIn, tokenOut,
    hre.ethers.parseEther("0.05"),   // <= 0.15 cap
    hre.ethers.parseEther("0.0502"), // non-zero output
    12,                              // <= 50 bps
    0                                // no pnl delta
  );
  const r1 = await tx1.wait();
  const ev1 = r1.logs.map(l => { try { return vault.interface.parseLog(l)?.name; } catch { return null; } });
  const stored = await vault.receipt(signal);
  console.log(`TX1_VALID=${tx1.hash}`);
  console.log(`TX1_STATUS=${r1.status} GAS=${r1.gasUsed.toString()} EVENTS=${ev1.filter(Boolean).join(',')}`);
  console.log(`RECEIPT.timestamp=${stored.timestamp.toString()} amountIn=${hre.ethers.formatEther(stored.amountIn)}`);

  // --- TX2: dangerous trade (> slippage cap) -> revert ---
  let tx2hash = "NONE", tx2status = "REVERTED", reason = "";
  try {
    const badSignal = hre.ethers.id("demo-danger-signal-1");
    const tx2 = await vault.executeTrade(
      badSignal, tokenIn, tokenOut,
      hre.ethers.parseEther("0.05"),
      hre.ethers.parseEther("0.05"),
      80,   // 0.80% > 0.50% cap -> must revert
      0
    );
    const r2 = await tx2.wait();
    tx2hash = tx2.hash; tx2status = String(r2.status);
  } catch (e) {
    reason = (e.reason || e.shortMessage || e.message || "").split("\n")[0].slice(0, 160);
  }
  console.log(`TX2_DANGER=${tx2hash}`);
  console.log(`TX2_STATUS=${tx2status} REASON=${reason || 'reverted by SlippageTooHigh guardrail'}`);

  // --- TX3 (circuit breaker): repeated loss to trip daily limit ---
  let cb = "";
  try {
    for (let i = 0; i < 3; i++) {
      const s = hre.ethers.id("loss-signal-" + i);
      await (await vault.executeTrade(s, tokenIn, tokenOut,
        hre.ethers.parseEther("0.1"), hre.ethers.parseEther("0.09"),
        5, -hre.ethers.parseEther("0.1"))).wait(); // -0.1 each, limit 0.25 -> 3rd trips
    }
  } catch (e) {
    cb = (e.reason || e.shortMessage || e.message || "").split("\n")[0].slice(0, 160);
  }
  console.log(`CIRCUIT_BREAKER=${cb || 'not tripped'}`);
  console.log(`HALTED=${await vault.halted()}`);

  const out = {
    network, chainId: Number((await hre.ethers.provider.getNetwork()).chainId),
    contract: addr, deploy_tx: vault.deploymentTransaction().hash,
    tx1_valid: tx1.hash, tx1_gas: r1.gasUsed.toString(), tx1_events: ev1.filter(Boolean),
    tx2_danger: tx2hash, tx2_status: tx2status, tx2_reason: reason || 'SlippageTooHigh revert',
    receipt_timestamp: stored.timestamp.toString(),
    circuit_breaker: cb, halted: await vault.halted(),
  };
  require("fs").mkdirSync("out", { recursive: true });
  require("fs").writeFileSync(`out/onchain-${network}.json`, JSON.stringify(out, null, 2));
}

main().then(() => process.exit(0)).catch((e) => { console.error(e); process.exit(1); });
