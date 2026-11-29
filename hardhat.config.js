require("@nomicfoundation/hardhat-toolbox");

/** HSK-compatible local chain for deterministic on-chain tests.
 *  Local network mirrors EVM of HSK testnet (133) / mainnet (177).
 *  For real networks, set HSK_TESTNET_RPC / PRIVATE_KEY env vars.
 */
module.exports = {
  solidity: "0.8.28",
  networks: {
    hardhat: { chainId: 133, hardfork: "shanghai" },
    hskTestnet: {
      url: process.env.HSK_TESTNET_RPC || "https://testnet.hsk.xyz",
      chainId: 133,
      accounts: process.env.HSK_PRIVATE_KEY ? [process.env.HSK_PRIVATE_KEY] : [],
    },
    hskMainnet: {
      url: process.env.HSK_MAINNET_RPC || "https://mainnet.hsk.xyz",
      chainId: 177,
      accounts: process.env.HSK_PRIVATE_KEY ? [process.env.HSK_PRIVATE_KEY] : [],
    },
  },
};
