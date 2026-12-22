# Trading & Financial Quant Reference

Apply these guardrails when tuning trading strategies, alpha factors, execution filters, or risk parameters on market/orderbook data.

## 1. Temporal integrity & leakage prevention

- **Chronological splits only**: use expanding/rolling Walk-Forward windows and a physically sealed final holdout. Never use random K-fold shuffling on time series.
- **Embargo gap**: drop a buffer between Dev and Holdout at least as wide as the longest rolling feature/regime window (e.g., 24h for multi-hour volatility/variance-ratio features) to eliminate cross-boundary leakage.
- **Strictly causal execution**: compute signals strictly from data available before order submission; never fill on the same bar's close or normalize features using full-sample statistics.

## 2. Execution realism & microstructure friction

- **Never optimize on zero-friction or optimistic-latency backtests alone**: always include calibrated fees, tick rounding, orderbook depth/fill-rate caps, and realistic arrival/cancel latency.
- **Multi-latency stress matrix**: evaluate across both empirical latency (multiple RNG seeds + scaled `1.5x / 2.0x` congestion) and deterministic latency tiers (e.g., `500ms / 1000ms / 1500ms / 2000ms`). Reject configurations whose edge relies on racing market makers or collapses under modest latency increases.
- **Adverse-selection audit**: compare `FILLED` vs `MISSED` (rejected/no-match) outcomes (`WR - avgPx` gap). Overly tight slippage caps often create a backtest mirage by rejecting favorable fills while still filling toxic adverse moves.
- **Respect tick discretization**: align price, spread, and slippage sweeps to the venue's real tick size so you do not overfit sub-tick decimals.

## 3. One-sided structural cliffs vs continuous levers

- **Identify venue/microstructure step boundaries explicitly**: survival-rate cliffs (e.g., price buckets where fill quality jumps discontinuously), hard risk caps, or fee-tier thresholds are *one-sided boundaries*—verify stability inward into the safe zone, not symmetrically across the cliff.
- **Center continuous levers**: entry timing windows, signal thresholds (`z-score`, `edge`), regime lookbacks, and liquidation/volatility filters should sit on broad ±10%–15% plateaus.

## 4. Regime slicing, tail skew & stop-tuning discipline

- **Slice by both calendar time and market regime**: evaluate early/mid/recent periods, low/high volatility, and trend vs chop independently. Check leave-one-best-day-out (LODO) to confirm profits are not a 1-day artifact.
- **Protect defensive gates**: regime-pause or crash-cooldown gates (`VR`, volatility, liquidation burst) naturally reduce PnL in easy/high-alpha periods—judge them on drawdown, worst/recent slices, and high-latency stress.
- **Watch high-probability negative skew**: strategies buying near certainty (`0.90+`) carry `10:1` payoff skew; verify consecutive-loss drawdown and survival under realistic win-rate compression.
- **Honor `NO-GO`**: when recent OOS edge decays toward transaction/adverse-selection noise across regimes, declare `NO-GO` or `SMALL-PROBE ONLY` rather than stacking extra filters to manufacture in-sample Sharpe.
