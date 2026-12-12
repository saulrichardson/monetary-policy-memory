# Historical floor-projection evaluation: results

**Adding the rate floor produces no incremental predictive improvement in the primary comparison.** With the prespecified frozen observation means, the bound is inactive at every one of the 74 distinct forecast origins. The linear, rate-clipped linear, and equilibrium-floor projections therefore coincide to numerical precision. Their principal low-rate-period error is projecting interest rates upward too soon, rather than predicting inadmissible negative rates. This is a diagnosis of the fixed source-policy/state specification, not evidence that actual lower-bound constraints were unimportant.

The protocol was recorded in `eolie_floor_validation_protocol.md` before these projections were scored. Existing unconstrained historical results motivated the extension. No parameter, endpoint, floor proxy, state estimator, or benchmark was changed after seeing the new results. The original counterfactual policy and synthetic floor-stress experiments remain separate.

## Experiment and historical anchors

Each origin uses the original source policy and a one-sided linear Kalman filter over the preceding 80 calendar quarters, including that origin. The primary inflation and rate offsets are the frozen 1984Q1–2007Q4 averages; sensitivity uses trailing 80-quarter means. The origin's mean remains fixed throughout its projected path. All three model methods share the same next-period state and actual inherited origin rate.

The primary floor is zero in observed annualized-log-percentage-point units. Its internal value is `(0 − rate_offset) / 400`; substituting the model's discount-factor-implied steady rate would impose the wrong observed floor. The predeclared positive-floor sensitivity uses 0.125 in the same observed units. This is a small effective-bound proxy, not an estimated floor or an assertion that every historical effective rate was above 0.125.

The dates deliberately include transition quarters. The Fed introduced its 0–0.25% target range on December 16, 2008, and lifted it effective December 17, 2015. The second episode began effective March 16, 2020, with liftoff effective March 17, 2022. Thus 2008Q4, 2015Q4, and 2022Q1 are mixed policy quarters; the reporting windows are broad low-rate episodes rather than claims that every observation was exactly constrained. Sources: [Federal Reserve forward-guidance timeline](https://www.federalreserve.gov/monetarypolicy/timeline-forward-guidance-about-the-federal-funds-rate.htm), [December 2015 implementation note](https://www.federalreserve.gov/newsevents/pressreleases/20151216a1.htm), [March 2020 implementation note](https://www.federalreserve.gov/newsevents/pressreleases/monetary20200315a1.htm), and [March 2022 implementation note](https://www.federalreserve.gov/newsevents/pressreleases/monetary20220316a1.htm).

One- and four-quarter endpoints are scored, not four-quarter-average inflation. Early targets in a window can originate before that window. Origin dates and `origin_in_target_window` are retained explicitly. No realized future shock, actual future floor duration, or subsequent policy announcement enters a projection. This matters because historical market expectations of the duration of the post-2008 low-rate spell were substantially shorter than its eventual realization. [Gust, López-Salido, and Smith, *The Empirical Implications of the Interest-Rate Lower Bound*](https://www.federalreserve.gov/pubs/feds/2012/201283/index.html)

These are mean-state, zero-future-innovation projections. They are not generally conditional expectations under the nonlinear constrained model and do not constitute a constrained nonlinear state filter. The piecewise-linear solution literature explicitly distinguishes its treatment from precautionary effects arising from future shocks. [Guerrieri and Iacoviello, *OccBin*](https://www.federalreserve.gov/pubs/feds/2014/201447/201447pap.pdf)

## Primary scores: frozen means and zero observed floor

The three model columns can be combined because their largest scored inflation difference is only 2.40×10⁻¹⁴ annualized log percentage points. Every model, persistence, and mean benchmark uses the same observed target rows. The table reports RMSE; complete RMSE, MAE, bias, full-sample counts, and paired counts for every specification are retained in `eolie_floor_validation_metrics.csv`.

| Target episode | Outcome | n at each horizon | Model RMSE, h=1 / h=4 | Persistence RMSE, h=1 / h=4 | Fixed-mean RMSE, h=1 / h=4 |
|---|---|---:|---:|---:|---:|
| 2008Q4–2015Q4 | Inflation | 29 | 3.181 / 3.189 | 3.621 / 4.336 | 3.229 / 3.229 |
| 2008Q4–2015Q4 | Rate | 29 | 0.716 / 2.836 | 0.273 / 1.044 | 5.128 / 5.128 |
| 2020Q2–2022Q1 | Inflation | 8 | 3.486 / 4.415 | 3.887 / 5.549 | 4.226 / 4.226 |
| 2020Q2–2022Q1 | Rate | 8 | 0.834 / 2.908 | 0.424 / 1.303 | 5.185 / 5.185 |
| 2017Q1–2019Q4 | Inflation | 12 | 1.116 / 1.062 | 1.277 / 1.586 | 1.298 / 1.298 |
| 2017Q1–2019Q4 | Rate | 12 | 0.377 / 1.411 | 0.259 / 0.713 | 3.652 / 3.652 |
| 2022Q3–2026Q3 | Inflation | 15 | 1.534 / 1.213 | 1.956 / 2.851 | 1.215 / 1.215 |
| 2022Q3–2026Q3 | Rate | 17 | 0.285 / 0.842 | 0.586 / 2.053 | 1.241 / 1.241 |
| Pooled low-rate episodes | Inflation | 37 | 3.249 / 3.491 | 3.680 / 4.625 | 3.469 / 3.469 |
| Pooled low-rate episodes | Rate | 37 | 0.743 / 2.852 | 0.312 / 1.105 | 5.141 / 5.141 |

Rates lose to persistence in both low-rate episodes at both horizons. Their errors are primarily upward: forecast-minus-observation bias is **+0.666 / +2.796 pp** at horizons one/four in the financial-crisis episode and **+0.749 / +2.874 pp** in the pandemic episode. The four-quarter pooled inflation projection improves on persistence but is slightly less accurate than the fixed mean. Improvement over persistence therefore does not by itself establish the value of the complete structural mechanism. Simple persistence and mean forecasts are useful benchmarks precisely because complex forecasting methods must improve on information already captured cheaply. [Hyndman and Athanasopoulos, forecasting benchmarks and evaluation](https://otexts.com/fpp3/toolbox.html)

A concrete example is origin **2020Q2**. The observed rate was 0.060 annualized log pp. The model projects **2.041 pp for 2021Q2**, while the later observed value is **0.070 pp**. The constrained projection is identical to the linear projection: a lower bound cannot lower a projection that is already above the bound. Similarly, from 2009Q1 the four-quarter projection is 2.691 pp for 2010Q1, compared with an observed 0.133 pp.

These examples illustrate premature projected liftoff, not perfect-foresight knowledge of when liftoff ought to have occurred. The experiment deliberately does not feed the eventual historical duration back into the model.

## Paired error uncertainty

Positive MSE differences mean the floor model is less accurate than the benchmark. The primary four-quarter-block intervals for rate errors relative to persistence are:

| Episode | Horizon | Floor minus persistence MSE | Descriptive 95% interval |
|---|---:|---:|---:|
| 2008Q4–2015Q4 | 1 | 0.438 | [0.377, 0.508] |
| 2008Q4–2015Q4 | 4 | 6.955 | [6.330, 7.525] |
| 2020Q2–2022Q1 | 1 | 0.515 | [0.418, 0.612] |
| 2020Q2–2022Q1 | 4 | 6.755 | [6.365, 7.145] |

For pooled low-rate inflation at h=4, the difference is −9.207 versus persistence, with interval [−18.452, −1.274], but +0.152 versus the fixed mean, with interval [−0.836, 1.092]. The floor-versus-linear and floor-versus-clipping differences are numerical zero; tiny floating-point signed differences are not predictive gains.

There are 2,000 paired circular calendar-block resamples per comparison, using block lengths four and two and seed 20261205. Missing outcome positions remain in the calendar. The pooled low-rate calculation resamples the two episodes separately, then combines squared-error sums with equal weight for each observed target; 2015 and 2020 are never made adjacent. Error comparisons account for paired forecasts and temporal dependence rather than assuming independent forecast errors. [Diebold and Mariano, *Comparing Predictive Accuracy*](https://users.ssc.wisc.edu/~behansen/718/DieboldMariano1995.pdf)

These are descriptive bootstrap intervals from short dependent samples, especially the eight-quarter pandemic episode. They are not precise coverage guarantees or a causal test of monetary policy.

## Rolling-mean and positive-floor sensitivities

Updating the offsets changes the underlying projections considerably, but this must be distinguished from adding a binding constraint. At zero observed floor, the complete rolling-mean comparisons are:

| Episode | Outcome | Floor-model RMSE, h=1 / h=4 | Persistence RMSE, h=1 / h=4 | Rolling-mean RMSE, h=1 / h=4 |
|---|---|---:|---:|---:|
| 2008Q4–2015Q4 | Inflation | 3.143 / 3.095 | 3.621 / 4.336 | 3.009 / 3.024 |
| 2008Q4–2015Q4 | Rate | 0.543 / 2.151 | 0.273 / 1.044 | 3.339 / 3.553 |
| 2020Q2–2022Q1 | Inflation | 3.647 / 4.761 | 3.887 / 5.549 | 4.691 / 4.755 |
| 2020Q2–2022Q1 | Rate | 0.470 / 1.273 | 0.424 / 1.303 | 1.400 / 1.583 |
| 2017Q1–2019Q4 | Inflation | 1.083 / 0.974 | 1.277 / 1.586 | 0.887 / 0.882 |
| 2017Q1–2019Q4 | Rate | 0.167 / 0.442 | 0.259 / 0.713 | 0.790 / 0.889 |
| 2022Q3–2026Q3 | Inflation | 1.480 / 1.325 | 1.956 / 2.851 | 1.431 / 1.490 |
| 2022Q3–2026Q3 | Rate | 0.563 / 2.124 | 0.586 / 2.053 | 2.929 / 3.017 |

Only **origin 2020Q2** activates the constraint under rolling means, for two projected quarters. The zero-floor operator lowers projected inflation relative to linear by 0.111 pp at h=1 and 0.024 pp at h=4, while raising the projected rate by 0.256 and 0.061 pp. The resulting pandemic-episode RMSE comparisons are:

| Outcome / horizon | Linear | Clipped linear | Equilibrium floor, b=0 | Equilibrium floor, b=0.125 |
|---|---:|---:|---:|---:|
| Inflation, h=1 | 3.62318 | 3.62318 | 3.64686 | 3.66376 |
| Inflation, h=4 | 4.75684 | 4.75684 | 4.76072 | 4.76359 |
| Rate, h=1 | 0.48478 | 0.46998 | 0.46998 | 0.46896 |
| Rate, h=4 | 1.27096 | 1.27096 | 1.27275 | 1.27430 |

At each floor value, the one-quarter rate improvement is reproduced by clipping alone. Equilibrium feedback supplies no additional one-quarter rate gain and worsens the inflation and four-quarter rate projections relative to linear. For b=0.125, its own clipped one-quarter rate RMSE is likewise 0.46896. The higher-floor proxy changes no other origin's constrained path. Under frozen means, it changes none at all: the independently audited minimum unconstrained rate over all primary paths and their 2,000-quarter continuations is 0.15614 pp, already above both candidate floors.

## Counts, verification, and scope of the conclusion

There are **74 distinct origins** in each of the four centering/bound configurations, hence 296 configuration-origin records. Of those origins, 43 produce at least one low-rate-episode target and 35 produce a positive-rate-control target; four origins belong to both sets because different horizons cross a window boundary. This is why those two counts should not be added as disjoint samples. Primary activation is **0/74 overall and 0/43 for low-rate-target origins**. Rolling activation is **1/74 overall and 1/43 for low-rate-target origins**, separately at each bound. Reporting two binding configuration-origin records does not mean two distinct historical events.

All solves converged. The two binding configurations pass the 160-versus-320-quarter check with zero difference at scored endpoints. The predictions retain 1,056 rows; 16 rows have missing inflation targets because the preserved CPI gap affects 2025Q4 and 2026Q1. The output has 80 score rows, covering every episode, outcome, horizon, centering choice, bound proxy, and the pooled low-rate comparison. Full and paired method counts coincide here because no constrained solve failed; separate failure-aware fields and an empty failures CSV remain part of the interface.

Independent audit reconstructs all projection endpoints using a separately implemented origin-only filter and matrix powers, with maximum discrepancy 3.6×10⁻¹⁵ pp. It recomputes every score/count, including pooled equal-target weighting, to within 1.8×10⁻¹⁵, and checks the private equations and policy rule directly for both binding rolling cases. Six evaluator tests protect future-data invariance, calendar timing and persistence age, no fallback after a horizon-check failure, stratified pooling, full-versus-paired failure counts, and rejection of missing calendar quarters. The projection solver has separate mathematical tests.

The bounded projection operator is implemented correctly and can change equilibrium outcomes when activated. This historical specification supplies little opportunity for that activation and no incremental primary forecasting skill. Its failures motivate examining the maintained state/observation/policy assumptions, but no additional fit or public-guidance extension is undertaken after observing these scores. This result should narrow claims about historical lower-bound relevance while leaving the separately stated stationary-memory counterfactual and controlled stress experiments intact.

The observations are the retained December 1, 2026 current-vintage CPI and effective-rate snapshots. Historical source information informed the structural calibration, so the early episode is a retrospective source-informed diagnostic, not a historical real-time forecasting contest. The later observations add useful checks without making a change in forecast accuracy causal evidence about an unimplemented monetary policy.

## Reproduction and artifacts

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m eolie.floor_validation --root .
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m pytest tests/test_eolie_floor_validation.py -q
```

The run requires the recorded protocol and retained data transformation. It writes only `eolie_floor_validation*` outputs: prediction rows, per-origin diagnostics, full and paired metrics, explicit failure records, and a JSON summary with source/data/protocol hashes. The figures are `eolie_floor_validation_scores` and `eolie_floor_validation_paths`, each PDF and PNG. The figures state the zero activation count and explain that the coincident model paths are the same projection, rather than hiding their overlap.

The independent audit is `scripts/audit_floor_validation.py`; rerun it after final source formatting or figure changes so its recorded hashes match the final files. These scores use a different common warm-start/target protocol from the earlier short positive-rate checks; their values should not be compared as if only the floor changed between those older experiments and this one.
