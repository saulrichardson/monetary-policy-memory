# Stage D and E6: where memory pays, and where the evidence puts people

**Files**
- Code: `src/communication_beliefs/bounds.py`. Tests: `tests/communication/test_bounds.py`. Figure: `figures/communication/e6_belief_surface.png`, built by `scripts/communication_e6_figure.py`.
- Evidence: `docs/communication/STAGE_D_EVIDENCE.md`, with source extractions in `docs/communication/evidence/`.
- Outputs:
  - `e6_belief_surface_gain{0.08,0.25}.csv`: every tuned rule.
  - `e6_surface_summary_*.csv`: one row per belief point.
  - `stage_d_regions_*.csv`: the region readout.
  - `e6_decay_profile_gain0.08.csv`: the optimizer check.

## What was done

1. **Evidence first.** Published survey and lab evidence was turned into ranges for λ (the share of forecasts consistent with the model) and λᵢ (the weight on the announced rate path). The regions were written down and committed (`85fb01e`) before the belief surface was computed.
   - This is a bound, not an estimate. λ and λᵢ are weights in a representative agent's forecast, not population shares, and no study measures them directly.
2. **The surface (E6).** Current-inflation and fading-memory rules were retuned at every point of an 11 × 11 grid of (λ, λᵢ), at learning gains .08 and .25. Tuning minimizes stationary loss under the baseline rate-volatility cap.
3. **Readout.** Memory's value is reported over each declared region.

## Correction made before reading results

The first E6 run left fading memory 0.03–3.6% *worse* than the current rule at 8 points. It also found no fading rule meeting the cap at points where a current rule existed. That cannot be a real result:
- With decay 0 the fading rule *is* the current rule, which a test now checks.
- So the tuner had stopped at local optima.

**Fix.** The fading tuner now also starts from the tuned current rule with decay 0, so fading can never end above current. The first run's files are kept with suffix `_run1_unnested`.

**Independent check.** At six points, including the zero-value band described below, decay was held fixed at ten levels and the other three parameters re-optimized from several starts.
- The tuned results match the profile minimum everywhere.
- Where the tuner picks decay 0, loss rises steadily as decay increases.

A coarse grid search alone could not settle this. It misses the tuned optimum by about 1.5 loss points, because the rate cap leaves only a thin feasible region.

## Results

Fading memory's loss relative to the current rule (%), over each declared region. Negative means memory helps.

| Region (λ; λᵢ) | g = .08: median [range] | Points where each rule is feasible (current / fading, of n) | g = .25: median [range] | Points where each rule is feasible |
|---|---|---|---|---|
| Households (0–.3; 0–.3) | −4.3 [−36.7, −0.7] | 15 / 16 of 16 | 0.0 (one point) | **1 / 1 of 16** |
| Told directly (.3–.6; 0–.3) | −14.7 [−37.3, −6.4] | 15 / 16 of 16 | −21.8 [−24.7, −21.1] | 4 / 9 of 16 |
| Professionals (.8–1; .8–1) | −9.7 [−16.9, −4.1] | 9 / 9 of 9 | −9.8 [−16.9, −1.0] | 9 / 9 of 9 |
| Rational expectations (1; 1) | −16.9 | 1 / 1 | −16.9 | 1 / 1 |

### 1. At household beliefs, the memory that pays is a different policy

At g = .08, fading beats current at every comparable household point. The winning rule there is **price-level-type**: little rate smoothing (ρ ≤ .3, median .08) and long memory (decay .64–1, median .90).
- This is not the rational-expectations design, which keeps full smoothing (ρ = 1) with decay .99.
- The large percentages at λᵢ ≈ 0 mostly reflect the current rule being squeezed by the rate cap. At (.2, 0) no current rule meets the cap at all.
- ~~E4 found that at low λᵢ this price-level-type rule does worse than current/shadow in a floor recession, so its stationary advantage does not carry over.~~ **Corrected by E7 (December 9).** The E4 finding was at λ = 1. Inside the household region the tuned fading rule beats current in every solved floor episode, by up to 57% depending on the depth of the decline (median 2.3% at 6–8 pp) (`E7_REGION_EPISODES_SUMMARY.md`).

### 2. With fast learning, household beliefs leave nothing to choose

At g = .25, 15 of the 16 household points have no rule in either family that meets the rate cap. The one feasible point, (0, .3), shows no gain from memory.

**Cap check (December 9, `e6_cap_sensitivity_gain0.25.csv`, `python -m communication_beliefs.bounds cap-check`).** The infeasibility comes from the cap, not from instability.
- Stable rules exist at every one of the 23 region points without a feasible pair. The calmest current rule needs 1.06–1.31× the capped rate volatility.
- With the cap relaxed to 1.5× (or 2×), both rules are feasible at all 23 points.
- **Households (λ, λᵢ ≤ .3):** fading beats current by 0 to 2.1% at 1.5× (best decay ≤ .47), and by at most 0.4% at 2×. Memory is worth about nothing there.
- **Told directly (λ .4–.5, λᵢ ≤ .3):** 1.4–9.7% at 1.5×, 0.6–3.4% at 2×.
- So "nothing to choose" should read: under the baseline cap no rule is feasible, and with the cap relaxed memory adds almost nothing at household beliefs.

### 3. The RE-style benefit needs both kinds of belief near their ceiling

The rational-expectations form of the rule (ρ = 1, decay .9–.99) gains at least 10% only at:
- g = .08: (λ, λᵢ) ∈ {(.9, 1), (1, .8), (1, .9), (1, 1)};
- g = .25: (λ, λᵢ) ∈ {(.8, 1), (.9, 1), (1, .9), (1, 1)}.

Only the professional region reaches this.

### 4. Raising only belief in the path can remove memory's value

At g = .08, for λᵢ between .5 and .8 with λ ≤ .6, memory is worth at most 0.65%, and the optimal decay is 0. The decay profile confirms this is real.
- On this surface, more trust in the path without more understanding moves people *out of* the region where price-level-type memory helps, and not yet into the region where RE-style memory helps.
- At g = .25 the band sits elsewhere (λᵢ ≈ .7–.9 at λ = .6–.8).

### 5. Moving beliefs matters more than choosing the rule

Under the best rule, median stationary loss is:

| Region | g = .08 | g = .25 |
|---|---|---|
| Households | 19.8 | 25.4 (one feasible point) |
| Professionals | 10.8 | 11.8 |
| Rational expectations | 9.3 | 9.3 |

The gap between regions is several times the gain from choosing memory within any one region. This compares the model at different parameter values. It is not an estimate of what any communication would achieve.

## How the question's answer changes

The earlier claim, "below roughly λ = .5 there is little to gain", was measured at λᵢ = 1 and stays true there. With the evidence-based household region, the answer becomes:
- **The memory rule designed for rational expectations needs λ ≥ .8–.9 *and* λᵢ ≥ .8–1.** That is far above what surveys and experiments find for households and firms.
- **At household beliefs, a different, price-level-type rule does better in stationary terms, and also in floor episodes where they exist** (E7). The RE-designed rule fails there. At fast learning no admissible rule exists.

## Limits

- The regions bound only the weights the model uses. Attention, understanding and trust are combined into λ and λᵢ as the model defines them.
- h is not bounded. The single realized make-up episode gives a reference hazard of about .05 per quarter, which is not a calibration.
- E6 is stationary. Floor episodes at the region points are in E7 (`E7_REGION_EPISODES_SUMMARY.md`).
- There is one rate cap and one loss. Feasibility at g = .25 depends on that cap; the cap check above shows the memory conclusion does not.
