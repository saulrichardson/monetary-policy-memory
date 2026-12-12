# Numerical investigation: Eo-Lie model

## Implemented scope

`src/eolie/model.py` independently implements the source's first-order rational-expectations equilibrium. It uses the nonlinear household primitives and price-reset recursion documented in `eolie_derivation.md`; it does not substitute a generic separable utility model. The price-markup disturbance coefficient contains its persistence because the markup sits outside the recursive price-setting auxiliaries. Removing that term materially changes the numerical benchmark.

All internal variables are quarterly decimal log deviations. Displayed inflation and interest-rate SDs multiply by 400; output-gap SD multiplies by 100. The state contains contemporaneous productivity, spending and markup disturbances, the previous interest rate, and policy-specific inflation-history states. `Solution.T`, `B` and `H` provide the observation-ready state-space system; `H` rows are inflation, output gap and nominal rate. Covariances are stationary, with independent innovations and a unique stable equilibrium.

## Source reconstruction

The four Table 2 cases are in `results/eolie_replication.csv`; all six source quadratic-loss weightings are in `eolie_replication_losses.csv`. Using the printed calibration, the source baseline SDs reconstructed here are 3.25981, 2.36903 and 3.13269, compared with 3.24, 2.37 and 3.15. The maximum discrepancy across all twelve reported SDs is 0.051879 percentage point, or 0.905% relative to its printed target. These are close reconstructions, not exact table reproduction to printed precision.

Independent derivation and rounding investigations do not explain the remaining difference. The source describes a second-order model solution but does not state the approximation convention for its printed SDs explicitly. We preserve the discrepancy and use the correctly derived first-order model consistently for all extensions. No claim is made to reproduce the separately reported consumption-equivalent Ramsey welfare costs.

At source feedback coefficients and rate smoothing 0.8, the quadratic loss with output weight 1 and rate-level weight 0.02 is 16.43496 for current inflation, 15.27716 for a 12-quarter rolling average, and 15.43816 for a geometric average with the same mean lag. The rolling average lowers loss 7.045%; the geometric average lowers it 6.065%. The rolling/geometric ranking contains a tradeoff: rolling has lower inflation and rate SDs, while geometric has a slightly smaller output-gap SD. These are model stabilization losses, not household consumption welfare.

## Exact analytical special case

With no output-gap feedback, geometric inflation memory and rate smoothing form two linear filters. Their combined transfer function is symmetric in the two decay parameters. Swapping rho=0.8 and delta=0.6 therefore leaves all unique-equilibrium impulse responses unchanged. The numerical check confirms this to floating-point precision. Introducing output-gap feedback breaks that equivalence because rate smoothing also filters output feedback. This establishes a precise equivalence limit without asserting that matching the mean lag makes all policy rules identical.

## Fair response tuning with a common activity constraint

The primary additional comparison holds rate smoothing at 0.8 and imposes a common stationary rate-level SD limit of 3.13269172885 annualized log percentage points, the source-calibration current-rule value. Each policy independently chooses inflation/output response coefficients in [1.01,20] x [0,3]. The memory alternatives are current inflation, a twelve-quarter rolling average, and geometric averaging with decay 11/13; the latter two have mean inflation-information lag 5.5 quarters before the additional rate filter.

Five-start SLSQP finds:

| Rule | Inflation response | Output response | Loss | Inflation SD | Output-gap SD |
|---|---:|---:|---:|---:|---:|
| Current | 2.45555 | 0.26397 | 14.81478 | 2.60230 | 2.80117 |
| Rolling 12 | 10.39249 | 0.80473 | 10.32488 | 2.03449 | 2.44734 |
| Geometric | 8.46103 | 0.72177 | 10.53289 | 2.06485 | 2.46435 |

All three rate-SD constraints bind and all coefficients are interior. Expanding the coefficient domain to [1.01,40] x [0,6] changes these loss values by less than 1.3e-10. Averaging's gain relative to the separately optimized current rule is 30.306% for rolling and 28.903% for geometric. The comparison does not hold individual realized rates or interest-rate-change variance fixed.

The rate-constraint frontier is in `eolie_activity_frontier.csv`; a very tight 0.75-times budget has no feasible current-rule solution found within the domain, and is retained with its numerical minimum-rate diagnostic. This is not silently plotted as a favorable finite loss.

Unconstrained response-optimization outputs remain as secondary diagnostics. They frequently reach the chosen upper coefficient bounds and are not evidence for a globally optimal real-world policy. They motivated the explicit primary activity constraint above.

## Robust design and resolution audit

The uncertainty exercise varies Calvo nonadjustment probabilities over {0.7,0.75,0.8,0.85,0.9}. This changes both the inflation/output-gap slope and the markup-shock loading. It is a declared structural sensitivity set, not an estimated confidence region. The common rate-SD limit must hold in **all five economies** for a robust candidate. A scenario-specific oracle instead chooses a feasible candidate separately for each economy. It is an informational benchmark, not an implementable policy under unresolved uncertainty.

The initial 288-policy menu is saved in `eolie_activity_menu.csv`. The final resolution audit expands it to 10,962 candidates over the same coefficient ranges and three memory families, containing every coarse candidate. Exactly 1,782 of these satisfy all scenario constraints; no equilibrium solve fails.

The finer-menu central-calibration choice is a rolling rule with inflation response 10.55 and output response 0.8. Its central loss is 10.32649, but it breaches the rate-SD budget in two scenarios. The fixed minimax-regret choice uses the same rolling window, inflation response 7.56579 and output response 0.75. It meets all five constraints, has central loss 10.72502, and incurs 14.699% worst-case regret relative to the scenario-specific finer-menu oracle. Its central stabilization cost is 3.859% above the nominal menu choice. These are exact selections within the enumerated finite menu, not a global continuous robustness theorem.

The coarse menu had cost 2.606% and worst regret 10.607%; the finer-menu oracle improves, so regret can rise even when the fixed-policy search also improves. Report the finer results as primary and retain this numerical-resolution sensitivity. Negative excess loss for an infeasible nominal choice is not valid regret: it is evaluated against an oracle subject to a constraint that the nominal choice violates. The main figure plots regret only where the nominal rule is admissible and shows budget violations separately.

## Verification and operating limits

The numerical checks independently compare Lyapunov covariance with long impulse convolution, shock-wise covariance addition, exact zero-memory nesting, the memory-filter interchange identity, normalization and matched mean age. Tests also reject an indeterminate rule. Results are in `eolie_checks.json`; `tests/test_eolie.py` is the CI-facing suite.

The stationary SD cap does not impose a lower bound or prevent extreme realizations. The source's positive steady rate and large Gaussian rate volatility imply nontrivial lower-bound crossing probability in the linear approximation. This is an unconstrained equilibrium experiment, not a solved zero-bound policy model. Empirical evaluation is the separate `eolie_validation` module and must not be confused with the source reconstruction or mathematical verification.

Reproduce with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src python -m eolie.run --root .`. This generates all source/extension tables, independent numerical checks and four PDF/PNG figures. The core run is deterministic; the fine menu is exhaustive. Numerical solvers still have finite tolerances and the continuous coefficient checks are multistart evidence rather than certified global proofs.
