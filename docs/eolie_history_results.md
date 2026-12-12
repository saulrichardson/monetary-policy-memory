# Historical-period findings

The protocol in `eolie_history_protocol.md` was specified before scores. Every declared bin and both endpoint horizons are retained in the metrics. The experiment uses the source current-inflation policy and structure; only two observation offsets update from the trailing 80 calendar quarters.

Inflation forecasts beat persistence in five of seven periods at both horizons, but the trailing mean remains competitive. Rate performance is uneven across eras. In 2008–15 the model loses clearly to persistence even with adaptive centering: RMSE 0.581/0.398 at one quarter and 2.179/1.315 at four quarters. The paired four-quarter-block intervals for the excess model MSE are positive at both horizons. This is a specific weakness in an unconstrained rate rule during sustained low rates.

The frozen/adaptive comparison uses the same filtering window and paired targets. Updating means improves 2016–19 rate RMSE from 0.415 to 0.177 at one quarter and 1.627 to 0.603 at four. It worsens 2022Q3–2026Q3 rate RMSE from 0.285 to 0.563 and 0.842 to 2.124. Observation-level drift is consequential, but trailing means are not a universally better fix. Do not compare these frozen scores directly with the earlier positive-rate episode scores: initialization and target sets differ.

Frozen-mean forecasts require origins at or after 2007Q4. For the 2008–15 four-quarter comparison, this leaves 29 targets rather than the 32 primary-method targets. The metrics therefore include `frozen_comparison_n` and `adaptive_rmse_on_frozen_targets`; use those with `frozen_model_rmse`. On the common 29 targets the adaptive/frozen RMSEs are 3.09510/3.18891 for inflation and 2.15096/2.83638 for rates. Other eligible later bins have complete shared targets.

Independent audit perturbed all future observations after 2000Q1, 2008Q1, and 2024Q1; earlier-origin predictions and offsets changed by exactly zero. All 822 prediction rows retain correct calendar horizons and unique variable/horizon/target combinations. A regression test protects the frozen-forecast common mask, alongside tests for future-data invariance, missing-quarter timing, and invalid calendar input.

The interpretation is a current-vintage retrospective baseline diagnostic. Early periods are source-informed, the flexible-price gap remains latent, and the structural model is not fitted separately to each regime. The exercise complements the counterfactual mechanism study; it does not identify the effects of an unimplemented averaging rule or validate a replay of any particular recession.
