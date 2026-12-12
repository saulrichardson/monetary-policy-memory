# What remains after optimizing policy memory

The original fixed-inertia comparison gives a 30.31% loss reduction for rolling averaging. Letting the current-inflation rule choose its own inertia substantially improves that comparator. At the exact rate-increment endpoint, the remaining gains are **13.74% for rolling averaging and 14.07% for geometric averaging**. Explicit averaging still helps, but the stronger comparator changes both the size of the result and the narrow ranking of averaging shapes.

## The endpoint is a defined policy

Write the instrument rule in impact coefficients:

\[
i_t=\rho i_{t-1}+k_\pi A_t+k_x x_t,
\qquad k_j=(1-\rho)\phi_j.
\]

As inertia approaches one, finite impact coefficients lead to the well-defined increment rule

\[
\Delta i_t=k_\pi A_t+k_xx_t.
\]

`solve_impact_descriptor` constructs this equation directly in the expectational descriptor system and solves its stable graph. It does not divide by zero or assign finite normalized feedback coefficients at the endpoint. A current-inflation increment rule already contains strong makeup behavior. With consistent zero histories, define the price-level deviation \(P_t=\sum_{s\le t}\pi_s\). Summing the rule gives

\[
i_t=k_\pi W(L)P_t+k_x\sum_{s\le t}x_s,
\]

where \(W(L)\) is the current, rolling, or geometric inflation filter. Thus the rules respond to different price-level statistics as well as cumulative output gaps. The normalized mean age of the overall rate filter is undefined at this endpoint; the finite averaging window remains meaningful.

Independent two-dimensional impact tuning uses the same rate-SD cap of 3.13269172885, the same objective, and the same impact domain for every family. Eleven starts converge for each family; all selected impacts are interior. Doubling the impact bounds changes losses by less than 5e-12. The cap binds within 6e-12 annualized percentage point.

| Increment rule | Inflation impact gain | Output impact gain | Inflation SD | Gap SD | Loss |
|---|---:|---:|---:|---:|---:|
| Current | 0.571667 | 0.106588 | 2.231135 | 2.461963 | 11.235497 |
| Rolling 12 | 1.733978 | 0.155647 | 2.067802 | 2.284764 | 9.692226 |
| Geometric, decay 11/13 | 1.523000 | 0.154289 | 2.044068 | 2.297960 | 9.655107 |

These are numerically verified endpoint solutions. The companion joint-tuning study profiles inertia below one and audits its search domain. Finite-grid and multistart evidence support the comparison; they do not certify a global optimum over arbitrary instrument rules.

## What causes the remaining gain

Each selected policy faces the full source distribution. We then decompose its covariance using independent shock innovations:

\[
\Sigma_j=T\Sigma_jT'+b_jb_j',\qquad
\Sigma=\sum_j\Sigma_j,\qquad
J=\sum_j J_j.
\]

The objective weights are 1 for annualized inflation variance, 1 for output-gap variance, and 0.02 for annualized rate variance. Variances and quadratic losses add across shocks; standard deviations do not. The same selected policy is used throughout this accounting.

For geometric averaging versus current inflation, spending shocks explain **51.15%** of the total loss reduction, markup shocks **48.16%**, and productivity **0.69%**. The rolling decomposition is nearly identical: 51.09%, 48.27%, and 0.64%.

The rule reallocates a fixed rate-volatility budget across disturbance patterns:

| Source of rate variance | Current | Rolling | Geometric |
|---|---:|---:|---:|
| Productivity | 0.6321 | 0.6765 | 0.6782 |
| Government spending | 5.5212 | 8.3292 | 8.2820 |
| Markups | 3.6605 | 0.8081 | 0.8535 |

All columns sum to the same total. Averaging uses much less rate variation in response to markup disturbances and more in response to spending disturbances. This is an endogenous property of one observable-feedback rule, rather than a separate policy selected for each shock.

A markup disturbance raises firms' desired prices and creates a stabilization conflict. The current-inflation increment rule responds sharply at once. Averaging promises more restraint later, affecting current price setting through expectations while reducing the initial contraction. For a one-source-SD positive markup innovation:

| Outcome | Current | Rolling | Geometric |
|---|---:|---:|---:|
| Initial annualized inflation, pp | 1.832 | 1.753 | 1.748 |
| Initial output gap, pp | -0.733 | -0.423 | -0.531 |
| Initial annualized rate deviation, pp | 0.734 | -0.010 | 0.082 |
| Quarter of largest absolute rate response | 1 | 11 | 4 |
| Cumulative output gap, pp-quarters | -4.316 | -4.624 | -4.634 |

Spreading restraint reduces squared fluctuations, even though cumulative output-gap loss in this markup episode is slightly larger. That distinction is economically meaningful: the reported percentage improvement measures the stated stabilization objective. Infinite cumulative responses in the table use \(H(I-T)^{-1}B\), rather than an arbitrary truncation horizon.

Geometric averaging's advantage over rolling averaging is only about 0.38% of rolling loss. Its total inflation variance is 4.1782 rather than 4.2758, while output-gap variance is 5.2806 rather than 5.2201. The ranking is a close tradeoff between lower inflation variability and somewhat higher gap variability. The rolling signal's abrupt expiration of observations is visible in its delayed rate peak and subsequent oscillation; geometric weights produce a smoother response.

## Distinguishing memory amount from placement

A current-inflation rule with inertia 19/21 has mean inflation-information age 9.5 quarters, matching rolling 12 or geometric decay 11/13 with inertia 0.8. After retuning feedback under the common cap, the matched-age comparison yields gains of 16.33% and 14.65%, respectively. Matching average age does not match the full weight distribution. It also leaves an economically relevant distinction: inertia delays output feedback as well as inflation feedback, whereas the inflation average delays only inflation feedback.

The exact geometric filter-swap identity at zero output feedback is verified to 2.43e-17 in impulse responses. Positive output feedback breaks that identity. A separate check confirms that equal mean age alone leaves different impulse responses, even at zero output feedback.

## Sensitivity to shock composition and objectives

The shock sensitivity retunes all three families at each scenario under the same fixed cap, with inertia bounded at 0.9999. All resulting choices reach that inertia boundary and have interior impact gains. These are controlled sensitivities around the source calibration, not estimated confidence intervals.

| Markup innovation variance relative to source | Rolling gain | Geometric gain |
|---|---:|---:|
| 0.5 | 11.53% | 11.99% |
| 1.0 | 13.74% | 14.07% |
| 2.0 | 13.40% | 13.59% |

Changing one shock's variance also changes total economic risk. A companion composition-only calculation rescales all innovation SDs so the original source current-inflation rule retains its original rate variance. Under this normalization, halving/doubling relative markup variance gives geometric gains of 11.11%/14.86%. The residual averaging gain survives both treatments.

Output-weight sensitivity is implemented in the companion tuning module, with source weight 0.048 and weights 0.25, 1, 2, and 4. Rate-weight changes have a special interpretation: whenever the rate cap binds for both selected policies, its penalty contributes the same additive term to their objectives. A change in the percentage improvement can then arise from the denominator without changing the underlying inflation–output tradeoff.

## Independent lower-bound review

The lower-bound implementation uses the same private equations, the actual lagged rate, a deviation floor of log(beta), and an exact unconstrained terminal stable graph. The additional natural-rate forcing has the correct sign in the Euler equation and is converted from annualized log percentage points to quarterly decimal units. Episode scores sum 80 quarters of squared displayed-unit deviations with weights 1, 1, and 0.02.

An independent audit eliminates history states to form a three-variable-per-quarter system. It obtains a linear map from policy wedges to rate-floor slack and solves Fischer–Burmeister complementarity, independently of the main solver's active-set masks. For all three rules at the persistent 6- and 8-percentage-point natural-rate stresses, it reproduces the main paths. The maximum discrepancy is 2.66e-9 displayed percentage point; the maximum objective difference is 1.95e-7 on a loss of 356.6. These numerical differences leave every substantive comparison unchanged.

At persistence 0.95 and an initial 6-point decline, floor-constrained losses are 17.590 for current, 13.802 for rolling, and 14.065 for geometric. At an 8-point decline, they are 356.577, 193.091, and 130.358. This confirms the reversal of the close rolling/geometric ranking as stress deepens. The corresponding floor durations at the stronger stress are 11, 16, and 13 quarters; a shorter spell at the floor does not by itself imply a smaller macroeconomic loss. These are deterministic announced-stress comparisons of frozen policies.

## Files and reproduction

The new implementation is `src/eolie/mechanism.py`, with independent checks in `tests/test_eolie_mechanism.py`. Principal outputs are:

- `results/eolie_mechanism_closure.json`: selected exact increment rules and expanded-domain audit.
- `results/eolie_mechanism_decomposition.csv` and `eolie_mechanism_contrasts.csv`: fixed-policy shock accounting.
- `results/eolie_mechanism_irfs.csv` and `eolie_mechanism_impulse_metrics.csv`: timing and cumulative effects.
- `results/eolie_mechanism_shock_mix.csv`: jointly retuned shock-variance sensitivities.
- `results/eolie_mechanism_floor_review.json`: independent complementarity checks.
- `figures/eolie_mechanism_accounting.pdf` and `eolie_mechanism_timing.pdf`, with matching PNGs.

Run from the project directory:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m eolie.mechanism --sensitivity
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m eolie.mechanism --audit-floor
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m pytest tests/test_eolie_mechanism.py
```
