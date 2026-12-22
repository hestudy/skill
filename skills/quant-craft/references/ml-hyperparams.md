# ML & Algorithm Hyperparameter Tuning Reference

Apply these guardrails when tuning ML models, ranking/scoring pipelines, calibration layers, or heuristic algorithm parameters.

## 1. Leakage-proof validation splits

- **Match split structure to deployment**: use chronological splits for temporal data, grouped splits when entities/users repeat, and stratified splits for rare classes.
- **Fit all stateful transforms inside folds**: scalers, imputers, target encoders, feature selectors, and probability calibrators must be fit strictly on each training fold—never on the combined dataset.
- **Guard the test set**: keep one locked test split untouched during search; if tuning stopping epochs or decision thresholds, fit them on an inner validation fold (nested CV), never on the final test set.

## 2. Multi-axis oracle beyond headline score

- Track **primary predictive metric** alongside **probability calibration** (Brier / ECE / log-loss), **worst-cohort / tail-slice performance**, and **operational cost** (p95 latency, memory, throughput).
- Enforce a minimum support/coverage floor on every slice so the tuner cannot boost headline accuracy by abstaining on hard inputs.
- Average stochastic training/sampling across multiple independent random seeds (`≥ 3–5`) before declaring a winner.

## 3. Coarse basin search & boundary awareness

- **Search log-scale basins first**: run a coarse Sobol/LHS sweep over high-leverage levers (learning rate, regularization strength, tree depth/capacity, loss weighting) to find 2–3 distinct model families/basins before local refinement.
- **Separate hard constraints from smooth levers**: hard memory/latency budgets, class-floor thresholds, or monotonic constraints act as *one-sided boundaries*—validate stability inward; check ±10%–15% joint plateaus on continuous weights, smoothing, and regularization terms.
- **Parsimony check**: compare against a simple baseline (linear/default/regularized model). Reject added complexity or extra features that fail to improve worst-fold and fresh-seed metrics consistently.

## 4. Red-team failure modes to audit

- **Multiple-testing inflation**: 200+ validation evaluations on a small validation set create illusory gains—verify on fresh seeds and inspect fold-to-fold variance.
- **Metric / reward hacking**: threshold gaming, class-prior collapse, or exploiting label artifacts that vanish under minor input perturbation.
- **Distribution-shift fragility**: test performance under synthetic covariate noise, missingness spikes, or temporal holdout drift; issue `NO-GO` if gains disappear outside the training distribution.
