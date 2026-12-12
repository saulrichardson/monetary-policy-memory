# Historical rate-floor projection evaluation: prespecified protocol

Recorded December 2, 2026 before the new constrained projections were scored. The existing historical unconstrained scores are known and motivated this extension. Preserve those results and the previous papers separately.

## Question and scope

Does solving the source baseline economy with an explicit nominal-rate floor improve one- and four-quarter projections of observed US inflation and the effective federal funds rate, compared with the same unconstrained economy and simple forecasting baselines?

The primary experiment holds the origin-state estimation procedure fixed and changes only the projection operator. It tests the incremental predictive value of the floor, including its private-sector expectation feedback. The state comes from the existing one-sided linear Kalman filter. Its plug-in state and zero future innovations define a certainty-equivalent conditional path. Because the constrained map is nonlinear, this path is not generally the conditional mean, and the combined procedure is not a fully specified constrained nonlinear filter. No future observed shocks, realized floor durations, or later policy announcements enter a projection.

Use the published baseline current-inflation policy (rho .8, phi_pi 1.5, phi_x .5), not the optimized counterfactual averaging rules. Structural parameters and shock law stay fixed at source values. This is a current-vintage historical diagnostic; source calibration contains pre-2009 information. Later observations supply additional postpublication checks. No new causal policy claim follows solely from lower forecast error.

## Data and observation map

Use the existing retained FRED CPIAUCSL and FEDFUNDS snapshots and complete-quarter transformation. Inflation = 400 Δlog(quarterly average CPI); nominal rate = 400 log(1+quarterly average FEDFUNDS/400). Missing CPI targets stay missing, and calendar time is not compressed. Retain raw-data hashes.

Observed inflation and rate equal model deviations multiplied by 400 plus their respective observation offsets. The primary offsets are frozen training averages from 1984Q1–2007Q4. A predeclared sensitivity updates each offset from the preceding 80 calendar quarters. Every projection keeps its origin's offsets fixed over the future horizon.

If the observed nominal floor is b, then its model-deviation value is (b−mu_rate)/400. The primary physical floor is zero; sensitivity uses 0.125 annualized log percentage point as a small positive effective-bound proxy. The source beta-implied steady rate cannot be substituted for mu_rate when mapping the empirical bound. The floor proxy is fixed before scoring and is not fitted to validation outcomes.

## Timing and methods

For every origin, filter the preceding 80 calendar quarters, including the origin, from the same stationary prior. The fixed-mean fit is available from origin 2007Q4 onward. The common shock-scale multiplier does not alter filtered point states. Use the mean state at that origin, propagate it one quarter, and explicitly set the inherited actual rate to the last observed rate in model-deviation units. That same initial state feeds all three model projections.

1. Linear: propagate the unconstrained source equilibrium.
2. Clipped linear: same inflation and output path; replace projected observed rates below b with b. Do not feed clipped rates back into private equations. This isolates the elementary mechanical bound correction.
3. Equilibrium floor: solve demand, pricing, actual-rate inheritance, and binding policy regimes jointly, with future innovations zero and a stable unconstrained terminal continuation.
4. Persistence: forecast the latest observed value at the origin.
5. Mean: forecast the same fixed or trailing observation mean used by that specification.

The main solve horizon is 160 quarters; compare with 320 for binding origins. Score one- and four-quarter endpoints, not average inflation over four quarters. Forecast row zero is the first quarter after the origin. No later outcome updates a multi-quarter projection before its target.

## Predeclared target windows

Low-rate episodes (including transition quarters):

- Financial-crisis and extended low-rate period: 2008Q4–2015Q4.
- Pandemic low-rate period: 2020Q2–2022Q1.

Positive-rate comparisons:

- 2017Q1–2019Q4.
- 2022Q3–2026Q3.

The quarterly endpoints follow historical policy episodes, rather than dates selected from projection performance. Four-quarter targets near an episode's beginning may originate before that episode. Keep this timing visible in the prediction table. Do not interpret every quarter in an episode as an observation exactly at the model floor.

## Scores and uncertainty

Report RMSE, MAE, bias and sample count for every method, episode, outcome, horizon and centering specification. Compare floor minus each method's squared error on identical observed targets. Use 2,000 paired circular calendar-block draws, primary block length four and sensitivity length two; seed 20261205. Preserve missing target positions. Small samples and dependent overlapping horizons limit interval precision.

A pooled low-rate comparison weights each observed target equally. Bootstrap the two low-rate episodes separately before combining their squared-error sums, so distant years are never treated as adjacent quarters. Do not use a favorable pooled score to omit an episode-level failure. Controls and both observation-center specifications remain visible.

Record how often the floor binds at the first projected quarter, within four quarters, and over the computational horizon. Measure the floor-induced change in inflation as well as rates. If the equilibrium and clipped projections coincide in a particular case, say so. If the floor rarely activates, interpret that as a limitation of the fixed policy/state specification, not evidence that actual low-rate episodes lacked binding constraints.

## Verification and failure handling

- Arbitrary inherited state with no active floor recovers the linear solution.
- Two different observation means map the same physical zero floor to zero observed rates.
- The first projected rate inherits the actual origin rate; horizons retain calendar timing.
- Binding projections satisfy private equations, actual-rate transitions, and max-rule conditions.
- Changing future observations cannot change any earlier-origin projection or baseline.
- The floor and clipped methods use the same initial state and origins as the linear method.
- Extending the terminal horizon preserves scored outcomes to numerical tolerance.
- Old zero-history stress scenarios remain unchanged after the additive state-initialization API.

Retain solver failures and their origin dates/statuses. Do not silently replace a failed equilibrium with clipping. Report full baseline scores and any complete-case paired subset separately if failures occur. An algorithm failure does not prove nonexistence.

## Reporting decision

All primary and sensitivity results will be retained regardless of sign. The paper will state whether the floor beats persistence, the mean, the linear model, and clipping, with a clear distinction between mechanical rate correction and equilibrium feedback. Any subsequent change to state estimation or use of public forward guidance will be labeled a separate extension with its own protocol before evaluation.
