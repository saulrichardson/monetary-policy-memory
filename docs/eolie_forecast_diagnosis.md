# Why are the historical rate forecasts weak?

The diagnostic identifies two influential modeling choices and one largely immaterial choice. Greater rate persistence improves rate forecasts substantially but severely worsens inflation forecasts. Updating the observation means helps in low-rate periods but hurts during the recent tightening. Giving the source filter a longer initialization history makes essentially no difference. None of these isolated changes establishes a superior joint inflation-and-rate forecaster.

## Procedure and what was held fixed

The [protocol](eolie_forecast_diagnosis_protocol.md) was written before computing these new scores. The previously reported post-2007 failures were already known, so this is a retrospective diagnostic, not a new blind holdout. Data are the retained December 1, 2026 current-vintage observations.

Development means use 1984Q1–1995Q4. The selection criterion is four-quarter-ahead **rate** mean squared error on 45 targets, 1996Q4–2007Q4. Each forecast uses only information through its origin. The three menus are selected separately; no combined winner is searched. Every policy candidate receives its own rational-expectations solution, observation loading, stationary covariance, and one-sided Kalman state inference. Private coefficients and source shock composition stay fixed.

The final selected procedures freeze. Fixed observation means are recomputed once from 1984Q1–2007Q4; trailing means and state histories thereafter follow their declared origin-only formulas. The assessment begins with origin 2007Q4 and ends at target 2026Q3. All methods share the same available targets. The first one-year target is 2008Q4, not 2008Q1. There are 72 one-year rate targets and 70 inflation targets, with missing calendar positions preserved.

| Changed component | Selected using pre-2008 data | Development rate MSE | Development inflation MSE |
|---|---|---:|---:|
| None: source | rho=.8, phi_pi=1.5, phi_x=.5; fixed means; 80-quarter filter | 3.5768 | 2.6498 |
| Policy only | rho=.98, phi_pi=1.25, phi_x=.25 | 1.8261 | 27.3012 |
| Means only | Trailing 40-quarter means | 2.2035 | 2.5936 |
| State history only | All observations since 1984Q1 | 3.5714 | 2.6451 |

These are one-year MSEs. The policy is selected from the 45 declared rules and sits on the high-persistence/low-feedback edge of that menu. It is the best discrete-menu rate prediction, not an identified historical policy rule or a continuous global optimum. The menu was not expanded after assessment. Its inflation failure was already obvious in development; it is retained to expose the cost of optimizing rate accuracy alone, not recommended as a replacement macroeconomic forecaster.

## Assessment results

Four-quarter forecast errors, 2008–2026, in annualized log percentage points:

| Method | Inflation RMSE | Rate RMSE | Rate bias |
|---|---:|---:|---:|
| Original source specification | 2.739 | 2.253 | +1.828 |
| Policy coefficients changed | 6.774 | 1.343 | +0.750 |
| Observation means changed | 2.792 | 1.594 | +0.057 |
| State initialization history changed | 2.739 | 2.253 | +1.828 |
| Last-observation persistence | 3.704 | 1.318 | −0.043 |
| Fixed training mean | 2.783 | 4.242 | +3.850 |

The rate-selected policy nearly matches persistence on pooled rate RMSE but loses substantially on inflation. The 95% paired four-quarter-block interval for its rate MSE minus persistence MSE is [−1.037, +0.824], centered on +0.066. It is not a demonstrated rate-prediction improvement over persistence. Relative to the source it improves rate MSE by 3.271, with interval [−4.537, −1.694].

Changing the means improves rate MSE relative to the source by 2.534, with interval [−4.410, −0.186]. Against persistence its difference is +0.803 with interval [−0.125, +1.769]. These descriptive intervals use 1,000 paired circular calendar-block resamples, block length four, fixed seed 20261203. They describe dependent historical errors after model development, not a causal effect of changing policy.

One-year rate RMSE by period makes the trade-off clearer:

| Period | Source | Policy change | Mean change | Persistence |
|---|---:|---:|---:|---:|
| 2008Q4–2015Q4 | 2.836 | 1.463 | 1.627 | 1.044 |
| 2016Q1–2019Q4 | 1.627 | 0.592 | 0.832 | 0.631 |
| 2020Q2–2022Q1 | 2.908 | 1.798 | 0.804 | 1.303 |
| 2022Q3–2026Q3 | 0.842 | 1.393 | 2.299 | 2.053 |

The shorter mean window tracks the prolonged low-rate environment more closely, reducing the source's strong upward rate bias. But trailing means lag the later tightening: its post-2022 rate bias becomes −2.053 percentage points, versus −0.108 for the source. This is evidence that centering matters to this forecasting specification. It is not evidence that a 40-quarter sample mean estimates a structural neutral rate, or that history can be summarized by this mean under a new policy.

The expanding state-history rule changes any assessed inflation or rate projection by at most **0.000676 percentage point** relative to the 80-quarter source filter. Shortening to one, four, or twenty quarters did not improve the declared development score. Thus the finite warm-start history is not a practically important explanation within this test. This result does not validate the latent-state interpretation or rule out different observation equations, measurement noise, nonlinear filtering, or omitted shocks.

## Two concrete episodes

| Origin → target | Observed target rate | Source projection | Policy-change projection | Mean-change projection | Persistence |
|---|---:|---:|---:|---:|---:|
| 2009Q1 → 2010Q1 | 0.133 | 2.691 | 1.178 | 1.765 | 0.183 |
| 2020Q2 → 2021Q2 | 0.070 | 2.041 | 0.469 | −0.132 | 0.060 |

Every model projection here is **linear and unconstrained**. This diagnostic changes one component at a time and does not combine that change with a new floor projection. In particular, the selected mean rule's negative pandemic projection shows that changing the observation specification can create cases in which a floor would matter; it does not demonstrate that the equilibrium floor improves that specification's forecasts. The earlier floor diagnostic, using its separately declared observation procedures, remains unchanged.

## Implication for the paper

The model is most defensible as a **conditional policy-mechanism experiment with limited empirical discipline**. Its inflation behavior and shock calibration can be confronted with data, while absolute forecasts of the policy-rate path remain sensitive to the maintained historical rule and observation means. Better rate persistence alone can fit rates while making inflation much worse. A plausible next predictive model would need a joint estimation objective and a carefully specified changing-policy/observation process, followed by genuinely new validation; this diagnostic does not provide them.

The exercise does not causally allocate forecast error among policy, means, and state assumptions, because these components jointly determine latent-state inference. No structural regime-switching model was estimated. The counterfactual optimized policies and earlier negative scores remain untouched.

## Verification and artifacts

- Twenty tests cover independent Kalman-map recovery with complete/missing observations, exact zero-noise observation matching, future-data invariance for all mean/history choices, final-assessment invariance of the pre-2008 selections, and complete calendar timing.
- All 53 menu entries solved successfully (45 policies, three mean rules, five state rules, including repeated source entries across menus).
- The independently implemented source predictions match all 294 rows of the existing shock-composition exercise within 5.4e−15 percentage point. This confirms that this exercise diagnoses the existing baseline rather than quietly changing it.
- `results/eolie_forecast_diagnosis_development.csv` retains every candidate and selection score.
- `results/eolie_forecast_diagnosis_predictions.csv` retains every paired endpoint, including missing targets.
- `results/eolie_forecast_diagnosis_metrics.csv` retains every declared method, outcome, period, and horizon.
- `results/eolie_forecast_diagnosis_summary.json` contains the frozen specifications, uncertainty, and protocol/data/source hashes.
- `figures/eolie_forecast_diagnosis.pdf` and matching PNG show joint prediction trade-offs and both example paths. Source and state-history paths overlap visually.

Reproduce with `OPENBLAS_NUM_THREADS=1 uv run python -m eolie.forecast_diagnosis --root .`. Code: `src/eolie/forecast_diagnosis.py`; tests: `tests/test_eolie_forecast_diagnosis.py`.
