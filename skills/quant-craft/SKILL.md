---
name: quant-craft
description: Out-of-sample numerical parameter tuning, global basin discovery, stress-regime ablation, boundary-aware plateau centering, and zero-context red-team audit loop for trading strategies, ML/algorithm hyperparameters, and simulation/game balance.
disable-model-invocation: true
---

# Quant Craft

Numerical tuning fails in two symmetric ways: overfitting needle-tip peaks under optimistic friction, or starving in a mediocre local basin and pruning real defensive gates. Discover distinct economic basins before polishing, classify one-sided structural boundaries separately from continuous behavioral levers, center continuous levers on joint neighborhood medians under realistic stress, and pass a zero-context strategic red-team audit before trusting any parameter set out of sample.

## 1. Load the domain reference(s)

Read the reference matching the tuning domain before touching parameters:

- **Trading strategies, quant factors & execution/risk gates** → [`references/trading-quant.md`](references/trading-quant.md)
- **ML models, ranking, calibration & algorithm hyperparameters** → [`references/ml-hyperparams.md`](references/ml-hyperparams.md)
- **Game balance, virtual economies & Monte Carlo/physical simulations** → [`references/sim-balance.md`](references/sim-balance.md)

## 2. Freeze the oracle, split & parameter taxonomy first

Before running any search, lock the evaluation contract in an experiment ledger (`ledger.md`):
- **Seal the final holdout**: isolate a chronological forward/holdout split (with an embargo gap covering the longest rolling feature window) that stays completely untouched until final verification.
- **Lock realistic friction & multi-objective guardrails**: use realistic cost/latency/noise models across multiple RNG seeds, a hard sample-size/activity floor (preventing trade-starvation gaming), and risk/tail bounds alongside the primary objective.
- **Classify every tunable parameter upfront**:
  - *One-sided structural boundaries*: known physical, tick, fee, survival-cliff, or hard-rule thresholds (e.g., an adverse-selection step boundary or stability limit). Test these **inward only**—never apply blind symmetric perturbation that pushes a valid optimum off a known forbidden cliff.
  - *Continuous behavioral levers*: lookbacks, thresholds, weights, caps, and sizing curves. These must sit inside broad symmetric plateaus.
- **Measure the untuned baseline** across all time/regime slices and stress modes to establish where performance actually leaks.

**Done when:** split, friction oracle, guardrails, parameter taxonomy, and full baseline diagnostics are written down before any parameter is tuned.

## 3. Discover distinct basins globally, then run stress-aware ablation

Avoid locking onto the first feasible point or over-refining a single local basin:
- **Global basin discovery**: run a coarse structured exploration (1D factor response + Latin Hypercube / orthogonal sweep across the full domain) scored by multi-regime, multi-seed, and stress-friction robustness. Extract **2–3 structurally distinct candidate basins** rather than minor variations of one point.
- **Stress-regime-aware ablation**: evaluate every defensive or regime-gating parameter by its incremental protection on the **weakest, most recent, and highest-stress slices** plus tail drawdown—never prune a defensive gate solely because it drags down returns in an easy or favorable training window. Drop a lever only when it adds no protection across stress slices and regimes.
- Log every round in `ledger.md` (`hypothesis → change → multi-slice & stress delta → keep/drop`).

**Done when:** 2–3 distinct basins have been compared head-to-head under stress and multi-seed evaluation, and every surviving lever justifies its degree of freedom.

## 4. Center on a boundary-aware plateau

Inside the winning basin, optimize for **neighborhood survival**, not single-point peak:
- Run **joint ±10%–15% perturbations** simultaneously across continuous behavioral levers, perturbing one-sided structural boundaries **inward only** and respecting discrete tick/grid steps.
- Rank finalists by **joint neighborhood median, P20 tail, profitable-neighbor share, and worst-stress retention** across multiple seeds. Eliminate sharp center-to-median cliffs (e.g., razor-thin slippage or threshold edges that collapse under small shifts or higher latency).
- Confirm stability on **fresh unseen RNG seeds** that were never used during selection.

**Done when:** center and perturbed neighborhood agree smoothly across fresh seeds and stress modes, with no cliff on any continuous lever or execution-friction axis.

## 5. Run a zero-context strategic red-team audit (`GO / REVISE / NO-GO`)

Treat your centered candidate as a draft and spawn a **fresh-context read-only subagent** (zero tuning history, strictly barred from the sealed holdout) to attack high-impact structural flaws—not micro-decimal tweaks:
- **Dropped-signal & basin blind spots**: did ablation prematurely kill a real defensive gate on an easy period, or trap the strategy in a high-skew / fragile-friction basin?
- **Snooping & multiple-testing leakage**: was any filter revived by peeking at a recent/validation slice without cross-regime justification, or are effective degrees of freedom excessive for the sample count?
- **Independent stress & perturbation verification**: the auditor runs its own fresh RNG seeds, joint perturbations, and severe friction/latency stress tests.
- **Mandatory tri-state verdict**:
  - `GO` — structural edge and plateau hold across regimes and stress;
  - `REVISE` — specific structural defects must be fixed and re-verified before freezing;
  - `NO-GO / SMALL-PROBE ONLY` — residual edge after realistic decay is too thin or non-stationary to justify full deployment; stop tuning rather than forcing a mirage.

Resolve valid `REVISE` findings and re-verify before locking parameters.

**Done when:** every valid structural critique is resolved and the final red-team verdict is recorded.

## 6. Single holdout verification and honest decay report

Freeze the final parameter file, run **one** clean evaluation on the sealed holdout (when available locally) across multi-seed and stress modes, and deliver a concise report:
- **Final frozen parameters**: label one-sided boundaries, continuous plateau centers, and untouched baseline defaults.
- **Baseline vs final comparison**: multi-seed metrics, regime/sub-period consistency, stress-mode retention, and joint neighborhood distribution.
- **Decay & vulnerability disclosure**: actual IS → OOS decay (or an explicit empirical decay haircut if forward-only), the red-team tri-state verdict, and the exact future regimes where the configuration is most vulnerable.
