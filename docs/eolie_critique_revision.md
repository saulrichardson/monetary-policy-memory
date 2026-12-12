# December 3 scientific revision

The revision addresses four critiques through distinct experiments. The core private economy and its published calibration remain unchanged. Policy comparisons solve new expectations equilibria; unfavorable objective and forecasting results remain part of the argument.

| Question | Experiment | Finding | Main record |
|---|---|---|---|
| What does averaging add when the comparator already remembers? | Exact rate-history kernels and a common markup impulse under equally tuned policies | Additional inflation filtering changes the timing of expected restraint; bounded fading lowers the reference stationary loss by 16.07% beyond the optimized increment rule | `eolie_contribution.md` and `results/eolie_contribution_summary.json` |
| What if the commitment may end? | Known quarterly abandonment hazard, fixed coefficients, permanent common current-inflation/actual-rate fallback; private expectations integrate all constrained branches | Fading/shadow expected loss rises from 47.06 at full credibility to 85.66 at 5%, 130.37 at 10%, and 239.83 at 20%; the initial contraction deepens before any switch | `eolie_credibility.md` and `results/eolie_credibility_summary.json` |
| Better under which priorities? | Retune all three families across twenty weight pairs; separately score cumulative contraction and the fixed-policy markup episode | Fading remains first in all twenty stationary settings, gaining 9.69–20.45%. Rolling overtakes fading above an output weight of 4.2835 in the markup-only fixed-policy comparison at rate weight 0.02 | `eolie_objective_sensitivity.md` and `results/eolie_objective_summary.json` |
| Why are historical rate forecasts weak? | Pre-2008 selection of policy, means, and state-history alternatives one group at a time; frozen procedures evaluated on previously examined later data | Rate fit responds to policy and means, but the selected policy seriously damages inflation forecasts; a longer filter history has negligible effect. No joint forecasting rescue | `eolie_forecast_diagnosis.md` and `results/eolie_forecast_diagnosis_summary.json` |

## Interpretation

The contribution is more precise than “memory helps.” The optimized current-inflation comparator already accumulates past inflation and output gaps. An added filter changes when an inflation observation affects the accumulated response. Its value depends on the objective and on whether agents expect the resulting promises to survive.

Credibility is the main new model extension. The abandonment probability is an assumption for sensitivity analysis, not an estimated central-bank characteristic. On switching, the fallback inherits the actual implemented rate and physical shock states, while discarding the extra inflation and shadow ledgers. The announced rule operates at impact. Expectations are recomputed consistently; benefits are not multiplied by an arbitrary credibility factor. Expected losses average realized squared deviations, which differ from squared deviations of the expected path.

Objective weights are normative priorities in specified units. Neither the reference quadratic criterion nor its alternatives are relabeled as consumption-equivalent welfare. The retuned stationary ranking, the fixed-policy conditional episode ranking, net cumulative contraction, and negative-gap area answer different questions and are reported separately.

The forecasting diagnostic uses linear unconstrained projections and is separate from the earlier floor test. Its post-2007 sample was already examined. Candidate procedures are chosen only on pre-2008 errors, but this remains a retrospective diagnostic. It supports the role of a conditional policy-mechanism study with data-disciplined shock uncertainty, rather than historically identified counterfactual magnitudes.

## Independent checks

- `scripts/audit_credibility.py`: separately solves scalar fallback equations and checks regime resets, direct private equations, branch weights, and expected losses.
- `scripts/audit_objectives.py`: reconstructs all sixty selected policy scores through fresh solutions and long direct impulse sums; independently recovers the conditional ranking threshold.
- `scripts/audit_forecast_diagnosis.py`: independent sequential-observation Kalman filter reconstructs all development candidates, forecast endpoints, metrics, and bootstrap contrasts; altering all post-2007 observations leaves selections unchanged.
- `docs/eolie_critique_manuscript_review.md`: checks scientific wording and source/result consistency, including expected versus conditional credibility outcomes and empirical scope.

All new modules, checks, generated tables, and both papers are included in `scripts/reproduce.py --checks --papers`. The reproduction manifest, release manifest, and release review record executable and delivery verification separately.
