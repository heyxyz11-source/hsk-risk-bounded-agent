#!/usr/bin/env node
// Compile AgentVault.sol with solc-js and write ABI + bytecode to build/.
const fs = require('fs');
const path = require('path');
const solc = require('solc');

const root = path.resolve(__dirname, '..');
const src = fs.readFileSync(path.join(root, 'contracts', 'AgentVault.sol'), 'utf8');

const input = {
  language: 'Solidity',
  sources: { 'AgentVault.sol': { content: src } },
  settings: {
    optimizer: { enabled: true, runs: 200 },
    outputSelection: { '*': { '*': ['abi', 'evm.bytecode.object', 'evm.deployedBytecode.object'] } }
  }
};

const out = JSON.parse(solc.compile(JSON.stringify(input)));
const errors = (out.errors || []).filter(e => e.severity === 'error');
if (errors.length) {
  for (const e of errors) console.error(e.formattedMessage || e.message);
  process.exit(1);
}
for (const w of (out.errors || []).filter(e => e.severity === 'warning')) {
  console.log('warning:', w.message.slice(0, 160));
}
const c = out.contracts['AgentVault.sol']['AgentVault'];
const build = path.join(root, 'build');
fs.mkdirSync(build, { recursive: true });
fs.writeFileSync(path.join(build, 'abi.json'), JSON.stringify(c.abi, null, 2));
fs.writeFileSync(path.join(build, 'bytecode.txt'), c.evm.bytecode.object);
console.log('OK: ABI', c.abi.length, 'entries; deploy bytecode', (c.evm.bytecode.object.length / 2), 'bytes');
