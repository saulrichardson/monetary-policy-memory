# Historical-period evaluation protocol

Defined December 1, 2026 before calculating the historical-period scores. This extension follows the fully tuned policy and rate-floor investigation; its purpose is to assess how the baseline model's observable dynamics travel across periods.

## Question and scope

How does the source model's forecasting performance vary across historical inflation/rate environments, and how much does a fixed observation mean contribute to that variation?

This is a retrospective current-vintage historical diagnostic. The source structural calibration contains historical information and is not re-estimated in real time. It cannot identify the causal effect of an unimplemented averaging policy. The existing postpublication check remains separate.

## Fixed data and model

Use the already retained FRED CPIAUCSL and FEDFUNDS snapshots. Keep the complete-quarter transformation and missing observations unchanged. Use the original current-inflation rule and structural dynamics for empirical forecasts, not counterfactual optimized policy coefficients.

For each origin, use the preceding 80 quarterly observations including the origin. Update the two observation offsets using available trailing-window means, then filter that same window from the stationary prior. Structural parameters and source shock ratios stay fixed; a common shock multiplier does not change point forecasts and stays at one. No observations after the origin enter the means, filter or persistence benchmark.

Forecast inflation and the policy rate at one- and four-quarter endpoints. Compare with (i) the latest actually observed value at the origin and (ii) the same trailing-window mean. Missing targets are excluded identically from every forecast method; missing quarters remain in calendar time. Record the age of the persistence observation.

For post-2007 origins, also evaluate the same warm-start filter using the original 1984–2007 observation means. The comparison with rolling means isolates observation-level drift while holding the information window and structural dynamics common.

## Reporting windows

Report all of these target-date bins, selected before scores: 1975–1983, 1984–1999, 2000–2007, 2008–2015, 2016–2019, 2020–2022Q2, and 2022Q3–2026Q3. These are historical comparison bins, not estimates of structural break dates. Early periods are retrospective source-informed diagnostics; postpublication periods supply later checks, including a period when the model's unconstrained-rate assumption is inappropriate.

For each variable/horizon/bin report common n, RMSE by method, bias, and model-relative-to-baseline skill. Paired four-quarter calendar-block resampling supplies descriptive uncertainty for differences in squared forecast error, with two-quarter blocks as sensitivity where sample length permits. The seed and every forecast origin/target are recorded. Small-period estimates are interpreted with their sample sizes.

The historical figure should show performance across all bins and the observed inflation/rate history, with low-rate periods visible. The paper should describe what travels across periods and what needs a changing observation/policy regime; it should not select only favorable periods.

## Verification gates

- Every fitting/filter observation date is at or before the forecast origin.
- Modifying future observations leaves all earlier-origin predictions unchanged.
- All methods use the same valid target rows.
- Four-quarter horizons retain calendar spacing across missing CPI quarters.
- Frozen and rolling mean forecasts use identical filter windows in their common post-2007 comparison.
