# E1: frozen memory rules under boundedly rational beliefs (preliminary)

Produced December 8, 2026.

- **Data:** `uv run python -m communication_beliefs.experiments` writes `e1_frozen_belief_grid.csv`.
- **Figure:** `figures/communication/e1_frozen_fading_vs_current.png`.

## Design

**Rules.** The three rules selected in the verified baseline (`results/eolie_memory_design_selected.json`), with coefficients frozen at their full-information values:

| Rule | Form |
|---|---|
| current | full rate persistence; current inflation |
| rolling | 13-quarter average |
| fading | accumulator, decay .991 |

**Economy.** Eo–Lie, with BGR beliefs plus learned rate expectations (`communication_beliefs.model`).

**Grid.**
- λ, λᵢ ∈ {0, .1, …, 1}
- g ∈ {.01, .08, .25}
- ρ_b = .95

**Loss.** The baseline stationary criterion: SD(400π)² + SD(100x)² + .02·SD(400i)².

**Checks.** At λ = λᵢ = 1 the baseline losses are recovered exactly, and the tests require it.

## Result

1. **Memory pays only when both channels are strong.** Fading beats the current-inflation rule only in the upper-right corner of the (λ, λᵢ) square, i.e. when both understanding and belief in the rate path are high.

   | g | Break-even λ (λᵢ = 1), fading | Break-even λ (λᵢ = 1), rolling | Break-even λᵢ (λ = 1), fading | Break-even λᵢ (λ = 1), rolling |
   |---|---|---|---|---|
   | .01 | .78 | .77 | ≈ .1–.2 | ≈ .1–.2 |
   | .08 | .76 | .77 | .44 | .48 |
   | .25 | .74 | .77 | .59 | .66 |

   Full rationality gives fading −16.9% (the baseline's unrestricted-fading figure) and rolling −13.8%, matching the baseline. At λ = .6, λᵢ = 1, g = .08, fading is **+13.5%** worse than the current rule and rolling +9.5%.

2. **The two channels play different roles.**
   - The λ threshold (≈ .75–.78) is nearly independent of the learning gain.
   - The λᵢ threshold rises steeply with the gain. Faster rate-learning makes distrust of the announced path more costly for history-dependent rules.

3. **The rolling window is fragile under rate-learning.** The 13-quarter rolling rule loses determinacy at 17 of 363 grid points (4.7%): 16 at g = .25 with λᵢ ∈ [.4, .7], and 1 at g = .08 with λᵢ = .1. Near those regions its losses explode (thousands of percent near λᵢ ≈ .2, g = .08). Fading stays determinate everywhere on the grid. This matches BGR's B.1 bound: rate-learning gains limit implementable paths.

4. **The current rule's loss falls as λ falls, with λᵢ = 1 and g = .08.** It goes from 11.24 at λ = 1 to 7.28 at λ = 0. The fading rule's loss instead rises, from 9.34 to about 10.6–11.3. Sluggish learners dampen how strongly the markup shock passes through on impact, which helps a rule that does not lean on expectations.
   - This reproduces BGR's observation that backward-looking expectations are less sensitive on impact.
   - It is *not* evidence that less understanding is welfare-improving in general. The loss is stationary only, with frozen rules and one shock structure.
   - The comparison across rules at fixed beliefs is the meaningful object.

**Rate-cap caveat (added after E2).** Frozen rules are not held to the baseline rate-volatility cap. As beliefs worsen, their rate SD rises above it: at g = .08 it is 3.2–3.3 at λ = .8–.9 and 3.5–3.7 at λᵢ = .8, against a cap of 3.13. E1 therefore measures the cost of *keeping* rational-expectations-designed rules, at unequal rate volatility. Use E2 (`E2_RETUNED_SUMMARY.md`) for the value of memory itself: once rules are retuned, fading never loses to the current rule.

## What this does and does not show

**It shows:** with rules tuned for fully rational expectations, the gains from policy memory in this economy depend heavily on people understanding the economy and believing the rate path. The break-even values are mechanism thresholds of the model, not estimates.

**It does not show:**
- That retuned memory rules lose. Retuning under each belief setting is E2.
- Anything about actual US shares. The parameters are not measured; that is Stage D.
- Anything about markup-loading consistency under learning. See the caveat in BGR_DERIVATION §3.
- Anything about the abandonment hazard h or the zero floor. Those come later.

## Next

- **E2:** retune each family under common constraints, both at each (λ, λᵢ) point and robustly over a declared range. Report whether memory survives once rules are designed for imperfect understanding (BGR found that WAIT does in its target-criterion setting).
- **E3:** add the abandonment hazard via the branch solver, with learner states inherited at the switch.
