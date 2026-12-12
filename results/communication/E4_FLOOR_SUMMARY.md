# E4: rate-floor recessions under hybrid beliefs (preliminary)

Produced December 8, 2026.

- **Code:** `communication_beliefs.episodes` (`HybridFloorEngine`)
- **Data:**
  - `e4_floor_episodes_gain0.08.csv`: E2-optimal rules at each belief point, depths 6 and 8.
  - `e4_baseline_policies_gain0.08.csv`: the baseline floor study's frozen policies, depth 8.
- **Figure:** `figures/communication/e4_floor_episodes.png`

## Design

This is the baseline severe-recession experiment, run under hybrid beliefs:
- A natural-rate decline of 8 (and 6) annualized pp, persistence .95.
- A policy-rate floor at zero in levels.
- Policies inherit either the *actual* rate or the *shadow* rate, which preserves unimplemented cuts.
- 80-quarter episode loss, with the baseline's weights.
- Perfect foresight after impact. Learners start at steady-state beliefs and extrapolate realized outcomes.
- g = .08, ρ_b = .95.

**Verification.**
- **Exact nesting.** At λ = λᵢ = 1, all six baseline policy/inheritance pairs reproduce `eolie.shadow_floor.FloorEngine` paths to ≤ 4e-17. Losses match: 356.58, 54.73, 193.09, 49.47, 130.36, 48.51.
- **Independent equation checks.** Every converged path satisfies BGR's infinite-horizon IS curve (11), the Phillips curve, learner beliefs rebuilt from outcomes, the max rule and inheritance. The largest residual is 2.7e-14.
- **Horizon.** Doubling the horizon to 320 quarters changes the first 80 quarters by 0.0 pp in the tested case.
- **Equilibrium search.** `spell_search` checks every single binding spell that starts in quarters 0–8 and ends by quarter 120. Where the regime iteration converged, it found exactly that equilibrium and no other.

## Results (depth 8)

### 1. Belief in the rate path is the decisive belief at the floor

At the floor, policy works only through promised future rates. If those promises are discounted, recessions become far deeper.

With λ = 1 and shadow inheritance, episode loss rises as λᵢ falls:

| λᵢ | 1 | .8 | .6 | .4 | .2 |
|---|---|---|---|---|---|
| Current rule | 55 | 139 | 294 | 539 | 894 |
| Gap trough | −3.9% | −6.0% | −8.6% | −11.4% | −14.3% |

Below λᵢ ≈ .6, paths fail the |gap|/|π| > 10 screen. They describe *amplification*, not trustworthy magnitudes. In stationary terms (E2), the same λᵢ range raised loss by only about 50%.

### 2. Shadow-rate inheritance matters more than memory form, and more so under imperfect beliefs

With actual inheritance, imperfect beliefs produce very large losses: 790 for current at λ = .9, and thousands once λᵢ < 1. Shadow inheritance keeps every λᵢ = 1 episode between 46 and 103 for all λ. It also produces far fewer equilibrium failures: 7 of 90 cases, against 16 of 90 with actual inheritance.

### 3. Memory form matters only when understanding is high

With λᵢ = 1 and shadow inheritance, fading against current:

| λ | 1 | .9 | .8 | .7 | .6 | .5 | ≤ .25 |
|---|---|---|---|---|---|---|---|
| Fading vs current | −16.7% | −16.7% | −13.1% | −8.0% | −3.6% | −0.3% | +0.4 to +1.5% |

The baseline's frozen fading/shadow policy behaves the same way: 48.5, 54.8, 63.0, 71.8, 78.5, 81.1 as λ goes from 1 to .5.

With low λᵢ, the E2 stationary optimum for fading is a price-level-type rule with no rate smoothing. It does **worse** than current/shadow in floor episodes (λᵢ = .4: 907 vs 539). **Stationary-optimal and episode-robust designs diverge** when the rate path is not believed.

### 4. Low understanding with full belief in the path gives mild floor episodes

At λᵢ = 1, low λ gives *lower* losses (λ = 0: about 65–79). Learners anchor expectations, so the deflationary feedback through expected inflation is muted. This matches E1's stationary observation. Again, it is not a welfare case for misunderstanding; the comparison across rules is the object.

### 5. No equilibrium is a real outcome under imperfect beliefs

In 23 of 180 E2-rule cases, and 8 of 66 baseline-policy cases, no perfect-foresight equilibrium with a single binding spell exists. These are concentrated where both λ and λᵢ are below 1 with actual inheritance, plus every rule at λ = λᵢ = .4.

The regime iteration cycles. If the floor is assumed to bind, anticipated policy lifts the notional rate above it. If it is assumed slack, the notional rate falls below. This is the known existence problem for occasionally binding constraints, made worse here by extrapolative beliefs. Multi-spell equilibria have not been excluded; a mixed-integer search (Holden-style) is the next check.

## Caveats

- Deterministic, perfect-foresight episodes with E2 coefficients (stationary-optimal, not episode-optimal).
- Learner beliefs start at steady state.
- No abandonment hazard inside the episode tree yet (E3 is stationary and survival-conditional).
- Magnitudes failing the 10% screen are amplification indicators only.

## Net contribution to the project question

At the floor, the binding communication requirement is that the **rate path is believed**. Understanding of the economy (λ) governs how much memory adds. Belief in the path (λᵢ) governs whether any promise-based policy, memory or shadow-rate, can escape the floor without severe amplification. Below roughly λᵢ = .6, no rule studied here keeps an 8 pp episode within the linear model's comfort zone.
