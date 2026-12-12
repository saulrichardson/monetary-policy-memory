# Historical rate-forecast diagnosis: recorded protocol

Recorded December 3, 2026, before calculating the new diagnostic scores. The existing post-2007 historical results have already been inspected. This is a retrospective, current-vintage diagnostic with training-only specification selection; it is not a newly blinded holdout or real-time forecasting competition.

## Question

Which restricted change most improves the source model's tendency to project policy rates upward too early: changing the fixed historical policy coefficients, changing the observation means, or changing how much preceding data infer the latent starting state? These changes are compared one at a time. They do not separately identify causal sources of misspecification because the equilibrium, observation map, and latent-state inference interact.

## Data and frozen structural assumptions

Use `results/eolie_validation_observations.csv`, already transformed from the retained December 1, 2026 CPI and federal funds rate snapshots. Preserve the complete quarterly index and missing outcomes. Inflation and rates are annualized log percentage points. The private-economy coefficients, three shock persistence values, and source shock composition remain unchanged. Common volatility scaling cannot change these filtered point forecasts and need not be refitted. Every candidate policy is solved as its own rational-expectations equilibrium.

The source comparator uses the current-inflation policy `rho=.8, phi_pi=1.5, phi_x=.5`, an 80-quarter one-sided filter initialized at the candidate model's stationary state distribution, and two fixed observation means. There is no added measurement noise. The first future state is the filtered origin state propagated once; the inherited rate follows the equilibrium transition, so no future observation enters a projection.

## Chronological selection procedure

1. Development observation means use only 1984Q1–1995Q4.
2. All selection scores use common four-quarter-ahead rate targets from 1996Q4–2007Q4; origins begin in 1995Q4. Each forecast uses only data at or before its origin. This is a 45-target development comparison.
3. The primary selection criterion is mean squared **four-quarter rate** error because premature rate increases are the defect under investigation. One-quarter rates and both inflation horizons are secondary outcomes, never specification-selection criteria.
4. Select the best candidate separately within each of the three menus below. Exact score ties retain the first candidate. Each menu includes the source specification.
5. Freeze all selected choices. For the post-2007 assessment, recompute only fixed observation means using 1984Q1–2007Q4. Trailing-mean and filtering rules then operate mechanically using origin-only information. No post-2007 score chooses coefficients, windows, or transformations.

## One-at-a-time menus

- **Historical policy:** keep fixed means and the 80-quarter filter; consider the Cartesian grid `rho in {.6,.8,.9,.95,.98}`, `phi_pi in {1.25,1.5,2}`, and `phi_x in {.25,.5,1}`. The 45 rules use the printed smoothing parameterization, `i_t=rho*i_(t-1)+(1-rho)*(phi_pi*pi_t+phi_x*x_t)`. Retain unsuccessful equilibrium solutions as failures rather than favorable predictions. Rank the source first for tie handling. This is a prediction-selected reduced policy specification, not a causal estimate of historical Federal Reserve preferences.
- **Observation means:** keep the source policy and 80-quarter filter; compare fixed means, trailing 40-quarter means, and trailing 80-quarter means. Freeze each origin's chosen means for its entire projection. This tests recentering, not a stochastic model of a changing inflation target or neutral rate.
- **Initial state:** keep the source policy and fixed means; compare a 1-, 4-, 20-, 80-quarter history and all observations since 1984Q1. Every filter begins from its stationary prior; only the amount of history changes. State-window choice is not proof that the model's latent shocks correspond to historical shocks.

No combined winner is selected and no coefficient updating or structural regime-switching model is fitted. Period-specific results can reveal where a fixed rule fails, but do not establish which historical policy change caused a failure.

## Post-selection assessment

Origins start in 2007Q4. Score one- and four-quarter endpoints through 2026Q3. The first four-quarter target is 2008Q4. Methods share identical observed targets; missing inflation targets remain missing. Retain the original source, the three selected single changes, last-observation persistence, and the fixed training mean. Report RMSE, mean error (forecast minus realized), MAE, and counts for all methods.

Report the complete 2008–2026 assessment and these predetermined historical windows: 2008Q4–2015Q4; 2016Q1–2019Q4; 2020Q2–2022Q1; 2022Q3–2026Q3. At 2009Q1 and 2020Q2, show the four-quarter projected rate versus the later observed rate. The training means and observations are revised current-vintage values, not the historical information set.

For pooled rate-horizon-four comparisons against source and persistence, retain calendar positions and use 1,000 paired circular block resamples, block length four, seed 20261203. Intervals are descriptive dependent-sample uncertainty rather than guarantees after model development. No favorable score will replace the existing negative result or justify a causal counterfactual claim.

## Verification and provenance

- Compare the independent linear-filter implementation against the existing filter with complete and partially missing observations.
- Assert filtered observations match the available current observations under the zero-noise measurement model.
- Alter future observations and verify all earlier-origin predictions and selected specifications remain invariant.
- Alter post-2007 data and verify training-only selected specifications remain invariant.
- Ensure one-quarter and four-quarter target dates are exactly one and four calendar quarters after the origin.
- Reject incomplete quarterly indices; never compress missing quarters.
- Record protocol, input, and source hashes with the output. Retain every menu candidate and selection score.

The useful outcome may be a narrower empirical role: a conditional mechanism model whose inflation projections are informative, while rate-path forecasting remains inferior to persistence. A negative diagnostic remains a result.
