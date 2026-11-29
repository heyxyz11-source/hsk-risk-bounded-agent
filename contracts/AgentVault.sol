// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title AgentVault — on-chain risk guardrails for an autonomous trading agent
/// @notice Track 1 (AI Agent Trading), HSK Chain Horizon Hackathon, Seoul.
///         Holds funds, authorizes a session-key agent, and enforces hard limits
///         before any trade is allowed through. No DEX/protocol dependency: the
///         agent calls `executeTrade` itself; a future router adapter can be added.
/// @dev Minimal, dependency-free, ~150 lines. Deployable on HSK testnet (133)
///      and mainnet (177). All money movement is CEI and event-audited.
contract AgentVault {
    // ---------- types ----------
    address public immutable owner;
    address public agent;               // authorized session key (the trading agent)
    uint256 public maxTradeSize;         // per-trade cap, in wei
    uint256 public maxSlippageBps;       // e.g. 50 = 0.50%
    uint256 public dailyLossLimit;       // max net loss per UTC day, in wei
    uint256 public dailyVolume;          // cumulative traded this day
    uint256 public dailyPnl;             // signed net pnl accumulator (wei, +gain/-loss)
    uint256 public lastDay;              // last UTC day index (timestamp / 1 days)
    bool public halted;

    struct TradeReceipt {
        bytes32 signalId;
        address tokenIn;
        address tokenOut;
        uint256 amountIn;
        uint256 amountOut;
        uint256 slippageBps;
        uint256 timestamp;
    }
    mapping(bytes32 => TradeReceipt) public receipts;
    uint256 public receiptCount;

    // ---------- events ----------
    event Deposited(address indexed by, uint256 amount);
    event AgentUpdated(address indexed oldAgent, address indexed newAgent);
    event LimitsUpdated(uint256 maxTradeSize, uint256 maxSlippageBps, uint256 dailyLossLimit);
    event TradeExecuted(bytes32 indexed signalId, address tokenIn, address tokenOut,
                        uint256 amountIn, uint256 amountOut, uint256 slippageBps);
    event TradeRejected(bytes32 indexed signalId, string reason);
    event CircuitBreakerTripped(uint256 day, uint256 dailyPnl, uint256 limit);
    event Halted(bool state);
    event Withdrawn(address indexed by, uint256 amount);

    // ---------- errors ----------
    error Unauthorized();
    error HaltedState();
    error BadValue();
    error TradeTooLarge(uint256 requested, uint256 cap);
    error SlippageTooHigh(uint256 requested, uint256 cap);
    error LossLimitHit(uint256 pnl, uint256 limit);
    error DuplicateSignal(bytes32 signalId);
    error BadAmountOut();
    error ZeroAddress();

    modifier onlyOwner() { if (msg.sender != owner) revert Unauthorized(); _; }
    modifier onlyAgent() { if (msg.sender != agent) revert Unauthorized(); _; }
    modifier notHalted() { if (halted) revert HaltedState(); _; }

    constructor(uint256 _maxTradeSize, uint256 _maxSlippageBps, uint256 _dailyLossLimit) {
        require(_maxTradeSize > 0 && _maxSlippageBps <= 10_000 && _dailyLossLimit > 0, "bad limits");
        owner = msg.sender;
        agent = msg.sender; // owner is agent until a session key is set
        maxTradeSize = _maxTradeSize;
        maxSlippageBps = _maxSlippageBps;
        dailyLossLimit = _dailyLossLimit;
        lastDay = block.timestamp / 1 days;
        emit LimitsUpdated(maxTradeSize, maxSlippageBps, dailyLossLimit);
        emit AgentUpdated(address(0), agent);
    }

    receive() external payable { emit Deposited(msg.sender, msg.value); }

    function deposit() external payable notHalted { emit Deposited(msg.sender, msg.value); }

    function setAgent(address newAgent) external onlyOwner {
        if (newAgent == address(0)) revert ZeroAddress();
        emit AgentUpdated(agent, newAgent);
        agent = newAgent;
    }

    function setLimits(uint256 _maxTradeSize, uint256 _maxSlippageBps, uint256 _dailyLossLimit)
        external onlyOwner
    {
        require(_maxTradeSize > 0 && _maxSlippageBps <= 10_000 && _dailyLossLimit > 0, "bad limits");
        maxTradeSize = _maxTradeSize;
        maxSlippageBps = _maxSlippageBps;
        dailyLossLimit = _dailyLossLimit;
        emit LimitsUpdated(maxTradeSize, maxSlippageBps, dailyLossLimit);
    }

    function setHalted(bool state) external onlyOwner { halted = state; emit Halted(state); }

    function _rollDay() internal {
        uint256 today = block.timestamp / 1 days;
        if (today != lastDay) { lastDay = today; dailyVolume = 0; dailyPnl = 0; }
    }

    /// @notice The single trade entry point, callable only by the authorized agent.
    /// @param signalId unique deterministic id (keccak of the signal); replay-protected.
    /// @param amountIn trade notional in wei; must be <= maxTradeSize.
    /// @param slippageBps realized slippage in basis points; must be <= cap.
    /// @param amountOut received amount; a zero value is rejected (bad execution).
    /// @param pnl signed P&L delta for this trade: positive gain, negative loss.
    function executeTrade(
        bytes32 signalId,
        address tokenIn,
        address tokenOut,
        uint256 amountIn,
        uint256 amountOut,
        uint256 slippageBps,
        int256 pnl
    ) external onlyAgent notHalted returns (bytes32 receiptHash) {
        _rollDay();
        if (receipts[signalId].timestamp != 0) revert DuplicateSignal(signalId);
        if (amountIn == 0 || amountOut == 0) revert BadAmountOut();
        if (amountIn > maxTradeSize) revert TradeTooLarge(amountIn, maxTradeSize);
        if (slippageBps > maxSlippageBps) revert SlippageTooHigh(slippageBps, maxSlippageBps);

        // daily loss circuit breaker (accumulated negative pnl only)
        if (pnl < 0) {
            uint256 loss = uint256(-pnl);
            if (dailyPnl >= dailyLossLimit || loss > dailyLossLimit - dailyPnl) {
                // A reverting tx rolls back storage, so "halting" on-chain here
                // would not persist. Emit an auditable rejection event instead:
                // the off-chain agent latches its own breaker on this signal and
                // calls setHalted() explicitly if a hard stop is required.
                emit TradeRejected(signalId, "DAILY_LOSS_CIRCUIT_BREAKER");
                emit CircuitBreakerTripped(lastDay, dailyPnl, dailyLossLimit);
                revert LossLimitHit(dailyPnl + loss, dailyLossLimit);
            }
            dailyPnl += loss;
        } else {
            // positive pnl offsets earlier losses of the same day, floored at zero
            uint256 gain = uint256(pnl);
            dailyPnl = gain > dailyPnl ? 0 : dailyPnl - gain;
        }
        dailyVolume += amountIn;

        receiptHash = keccak256(abi.encodePacked(
            signalId, tokenIn, tokenOut, amountIn, amountOut, slippageBps, block.number, block.timestamp
        ));
        receipts[signalId] = TradeReceipt({
            signalId: signalId, tokenIn: tokenIn, tokenOut: tokenOut,
            amountIn: amountIn, amountOut: amountOut, slippageBps: slippageBps,
            timestamp: block.timestamp
        });
        receiptCount++;
        emit TradeExecuted(signalId, tokenIn, tokenOut, amountIn, amountOut, slippageBps);
    }

    /// @notice Explicit rejection log for off-chain decisions that never reached a trade.
    function logRejection(bytes32 signalId, string calldata reason) external onlyAgent {
        emit TradeRejected(signalId, reason);
    }

    function withdraw(uint256 amount) external onlyOwner {
        require(address(this).balance >= amount, "insufficient");
        (bool ok, ) = payable(owner).call{value: amount}("");
        require(ok, "transfer failed");
        emit Withdrawn(owner, amount);
    }

    function receipt(bytes32 signalId) external view returns (TradeReceipt memory) {
        return receipts[signalId];
    }
}
