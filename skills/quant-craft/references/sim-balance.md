# Game Balance, Economy & Simulation Tuning Reference

Apply these guardrails when tuning game combat/progression curves, virtual economies, control loops, or physical/Monte Carlo simulations.

## 1. Conservation laws & hard invariants first

- Write down non-negotiable invariants before tuning: currency faucet-vs-sink balance, inflation/deflation bounds, win-rate or time-to-kill (TTK) target bands, resource conservation, energy/stability bounds, and strict absence of `NaN`/divergence/overflow.
- Separate **hard structural breakpoints** (level caps, cooldown floors, stability limits, tick quantization—*one-sided boundaries*) from **continuous tuning curves** (drop rates, scaling exponents, damage/cost multipliers—*symmetric plateau levers*).

## 2. Adversarial & extreme-cohort simulation (not average-case only)

- Never balance solely against naive/average simulated agents. Include:
  - **Min-max / exploit policies**: greedy optimizers that abuse the highest-ROI loop or cheapest dominant strategy;
  - **Edge cohorts**: new/resource-starved users, extreme late-game compounding states, and high-concurrency/load spikes;
  - **Multi-seed Monte Carlo**: run enough independent seeds to measure P5/P50/P95 outcomes, not just the mean.

## 3. Multi-phase slicing & Pareto trade-offs

- Slice results across **early / mid / late progression** (or startup / steady-state / shock recovery) and repair the most broken phase first instead of letting global averages hide late-game runaway inflation or dead early-game stalls.
- Expose explicit **Pareto trade-offs** (e.g., engagement pace vs inflation risk, responsiveness vs overshoot) rather than collapsing conflicting goals into an arbitrary weighted sum that invites reward hacking.

## 4. Plateau robustness & red-team audit

- Perturb continuous balance curves jointly by ±10%–15% to verify that small player-meta shifts or patch adjustments do not trigger sudden runaway loops, dominant single-strategy collapse, or numerical instability.
- Have a zero-context red-team subagent attempt to **break the tuned system** (finding infinite loops, degenerate strategies, boundary overflows, or untested late-game horizons) and report exact safe operating ranges plus residual exploit risks.
