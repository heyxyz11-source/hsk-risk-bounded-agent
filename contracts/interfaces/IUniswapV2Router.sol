// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title IUniswapV2Router — minimal interface compatible with HSKSwap / UniswapV2 routers.
/// @notice OPTIONAL adapter interface for the hackathon bonus. The core AgentVault
///         never requires a DEX; this only lets a judge see a clean swap path.
interface IUniswapV2Router {
    function swapExactTokensForTokens(
        uint amountIn,
        uint amountOutMin,
        address[] calldata path,
        address to,
        uint deadline
    ) external returns (uint[] memory amounts);

    function getAmountsOut(uint amountIn, address[] calldata path)
        external view returns (uint[] memory amounts);
}
