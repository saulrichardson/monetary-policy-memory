# Historical conditional forecasts with an explicit nominal-rate floor

## Role of this module

`src/eolie/floor_forecast.py` supplies three forecast operators from one common, historically inferred state. It does not select historical periods, fit coefficients, choose observation means, or score forecasts. Those decisions belong to the separately defined empirical protocol and evaluation wrapper.

The source structural calibration and original current-inflation policy define the empirical baseline. This is a test of whether imposing a rate floor improves the baseline model's conditional forecasts. It is distinct from the optimized-policy recession experiments and does not use their selected coefficients.

The three operators share the same posterior state, inherited actual rate, fixed origin observation offsets, and zero future innovations:

1. **Linear:** project the source linear equilibrium.
2. **Clipped linear:** leave the linear inflation forecast unchanged and replace only the projected observed rate by its maximum with the physical floor.
3. **Resolved floor:** solve demand, pricing, policy, and history jointly under the rate constraint and anticipated constraint duration.

Any difference between the third and second operators' inflation forecasts therefore comes from the equilibrium re-solution, rather than mechanically altering the predicted rate.

## Timing and inherited state

Let `s_t` be the posterior state after all available observations through forecast origin `t` have been processed by the existing linear Kalman filter. It contains current source shocks, the previous rate, and any required policy history. With no new innovation, the first forecast quarter begins from

\[
\widetilde s_{t+1}=T s_t.
\]

Its `lag_rate` entry is explicitly set to

\[
\widetilde s_{t+1,\mathrm{lag\_rate}}
=\frac{r_t^{\mathrm{obs}}-\mu_{r,t}}{400},
\]

where the observed rate and its offset use the annualized log percentage-point units of the existing data transformation. Under zero measurement noise and an observed current rate, this insertion equals the corresponding entry of `T @ s_t` to numerical precision. The difference is recorded as a diagnostic. All three operators use precisely the same inserted state, including when a caller deliberately supplies a different actual-rate condition.

Array row `0` is the prediction for `t+1`; row `3` is the prediction for `t+4`. No array row forecasts the origin itself. The unconstrained reference consequently equals

\[
\widehat y_{t+h|t}=\mu_t+400H_{\{\pi,i\}}T^{h-1}\widetilde s_{t+1}.
\]

If the rate insertion has zero numerical effect, this is the existing `mu + 400*H*T^h*s_t` forecast exactly.

`solve_from_state` is a lower-level continuation solver: its first period uses the state supplied to it without advancing it. The caller must therefore pass a state at `t+1` for a forecast beginning in that quarter. It supports arbitrary inherited shock, rate, and inflation-history coordinates.

## Physical rate floor and observation offsets

The observation map remains

\[
\pi_t^{\mathrm{obs}}=\mu_{\pi,t_0}+400\pi_t,
\qquad
r_t^{\mathrm{obs}}=\mu_{r,t_0}+400i_t,
\]

with both offsets fixed at the forecast origin `t_0` throughout the projected path. The input `observed_rate` is the transformed rate in this map, not the raw FRED FEDFUNDS percentage value.

A physical rate floor `r_min` in observed annualized log percentage points maps to the internal quarterly deviation

\[
\underline i_{t_0}=\frac{r_{\min}-\mu_{r,t_0}}{400}.
\]

The primary zero floor therefore uses `-mu_rate/400`. The API also accepts a declared positive floor through `observed_floor`, including the protocol's `0.125`-point sensitivity. A change in the inflation observation mean does not create an additional floor shift or enter observed inflation twice.

This observation-based floor differs deliberately from the earlier source-steady-state stress experiment's `log(beta)` floor. The latter used a zero inflation target and the source nominal steady rate. Historical forecasting already uses estimated observation offsets, so its zero nominal-rate restriction must be expressed in that same measurement map. The module preserves the common private equations and centering convention across all three operators.

The floor must lie below the frozen observed rate mean, so that the unconstrained terminal steady state is feasible. A mapping violating this condition is rejected explicitly.

## Solver reuse and acceptance

The only change to `src/eolie/floor.py` is an additive `initial_state` keyword in `solve_episode`. If omitted, the original surprise-episode behavior is unchanged: the three initial shock coordinates are supplied and all inherited policy states are zero. If supplied, it must have the correct finite state dimension and its first three entries must agree exactly with `initial_shocks`. It replaces the initial-state right-hand side; no private, transition, policy, or terminal equation changes.

`solve_from_state` supplies the source linear solution and descriptor matrices to that same solver. Proposed binding regimes use the actual-rate rule

\[
i_s=\max\{\underline i_{t_0},\rho i_{s-1}+(1-\rho)
 (\phi_\pi A_s+\phi_x x_s)\},\quad s\geq t_0+1.
\]

The inherited rate is actual, including at the first forecast period. The stacked solution resolves the private equations and policy-history transitions, uses the unconstrained stable graph as terminal continuation, and checks that continuation for later floor violations. There is no rate-path clipping inside the resolved solver.

The main computational horizon is 160 quarters. The evaluation protocol repeats binding cases with 320 quarters to check the scored endpoints. Each solve also checks 2,000 quarters of its unconstrained continuation. Solver statuses, equation residuals, initial-state residuals, and binding indicators remain exposed.

If the constrained path fails verification, `ForecastBundle.floor` is all NaN and the original failure status is retained. Linear and clipped predictions remain available for diagnosis. A failure is never replaced by the clipped baseline and must remain visible to the evaluation layer, which controls fair target masks and failure reporting.

## Public API

```python
from eolie.floor_forecast import forecast_from_origin, solve_from_state

bundle = forecast_from_origin(
    solution,            # fixed source-policy linear equilibrium
    posterior_state,     # filtered using observations through the origin
    observation_mean,    # [inflation, rate], annualized log pp
    observed_rate,       # actual origin rate in the same transformed units
    observed_floor=0.0,
    horizon=160,
)

one_quarter = bundle.floor[0]
four_quarter = bundle.floor[3]
accepted = bundle.status == "converged"
```

`bundle.linear`, `bundle.floor`, and `bundle.clipped` all have shape `(horizon, 2)`, ordered inflation then rate. The bundle also contains:

- `initial_state`: the common inherited future state after actual-rate insertion.
- `observation_mean`: a copy of the two frozen offsets.
- `constrained`: the full `FloorSolution`, including internal inflation/gap/rate paths, states, notional rates, binding periods, solver status, and equation diagnostics.
- `diagnostics`: floor mapping, observed origin rate, its reconstruction from the linear posterior, insertion difference, first forecast-period index, binding counts, and number of clipped linear rate projections.

The API accepts no future observations. The evaluator is responsible for ensuring that posterior inference and offsets use only origin-available data and that targets are matched at unchanged calendar horizons.

## Verification completed before historical scoring

Fourteen new tests in `tests/test_eolie_floor_forecast.py` pass, alongside the eleven existing floor tests. They check:

- Exact linear recovery from arbitrary inherited history for current, rolling, and geometric rules.
- Bit-for-bit equality between the original surprise-episode API and an explicitly equivalent full initial state.
- Physical floor mapping at two observation-rate means and two physical floors.
- Correct one- and four-quarter endpoint timing and actual-rate insertion.
- A deliberately different observed rate being imposed identically in every operator.
- Direct demand and pricing equations on a binding forecast path.
- Unchanged clipped-baseline inflation and changed resolved-floor inflation.
- Agreement of binding forecasts at 160 and 320 quarters.
- A synthetic origin-only filter and its forecasts being exactly invariant to changes in later observations.
- Explicit failure output rather than substitution of a clipped path.
- Rejection of inconsistent inherited states and infeasible terminal floor mappings.

Ruff and type checks pass for the new module and additive solver change. The source calibration and earlier default episode calculations are preserved. The historical evaluator and independent audit provide the separate evidence about empirical forecasting performance.

## Interpretation

The common historical state is inferred under the linear model. The resolved path conditions on that state and sets future innovations to zero; it is not a nonlinear filter or the full conditional expectation integrating over future shocks and uncertain states. This shared-state design isolates the forecast operator's treatment of the constraint. Its comparison with the clipped baseline measures whether resolving private behavior adds forecasting value beyond enforcing the rate inequality mechanically.

Any predictive finding must therefore be stated as a result for this conditional forecasting procedure, the declared observation offsets, periods, and baselines. The solver itself produces no historical accuracy claim.
