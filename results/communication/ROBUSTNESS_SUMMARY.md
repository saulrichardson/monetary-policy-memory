# Robustness of E2 (R1–R3), preliminary

Produced December 8, 2026.

- **Code:** `communication_beliefs.robustness`
- **Data:** `r1_robust_rules.csv`, `r1b_robust_rules_gain0.08.csv`, `r2_rho_b_sensitivity.csv`, `r3_rolling_window.csv`

## R1: one rule for unknown beliefs

**Setup.**
- One coefficient set per family minimizes the *mean* loss over a declared belief range. The baseline rate-SD cap must hold at **every** point.
- Comparison: each robust rule against the rule tuned to the true beliefs. The gap is *regret*.

**Ranges.**
- **Full:** λ, λᵢ ∈ {.6, .8, 1} × g ∈ {.08, .25}, 18 points.
- **Gentler:** g = .08 only, 9 points.

| | Full range | Gentler range |
|---|---|---|
| Robust fading vs robust current, mean loss | −0.9% (18.31 vs 18.48) | −0.8% (13.87 vs 13.98) |
| Mean regret, current | 24.0% | 10.5% |
| Mean regret, fading | 31.1% | 15.6% |
| Robust fading form | ρ = .52, decay ≈ 1 | ρ = 1, decay = .87 |
| Robust rolling (13q) | **no feasible rule** | 14.26 (worse than current) |

Rules tuned to the true beliefs, by contrast, give fading an average gain of −5.5% on the full range.

**Reading.**
1. When the bank does not know how well people understand and believe it, almost all of memory's advantage disappears. The cap must hold where beliefs are worst, so the rule's responses are muted everywhere. Fading still wins where beliefs are good and loses where they are poor. On the full range, λ = 1 gives −0.6 to −4.1% and λ = .6 with g = .08 gives +3.8 to +6.0%. On the gentler range, λ = 1 gives −2.9 to −6.7% and λ = .6 gives +2.4 to +4.2%.
2. **Memory rules depend more on knowing beliefs.** Regret is 1.3–1.5 times larger for fading than for the current rule. The value of measuring understanding and trust is therefore higher precisely for history-dependent policy. This is the model-side case for the project's text and survey measurement.
3. These magnitudes depend on requiring the cap at every point. A cap that only has to hold on average would allow stronger responses. That is not yet run.

## R2: learner persistence ρ_b ∈ {.90, .99}

The E2 pattern holds: fading's gain shrinks from −16.9% (λ = 1) to about 0 (λ ≤ .4), and the optimal decay falls with λ.

Exception: at ρ_b = .99, a small gain (−0.6 to −2.3%) persists at low λ, with decay ≈ .72–.75 rather than heading to zero. Near-unit-root learners make memory mildly useful even without model-consistent agents. This is plausibly a pre-emption effect against belief drift, as in BGR's pre-emption term.

## R3: re-optimized rolling window

| λ (λᵢ = 1, g = .08) | Best window | vs current | vs fading |
|---|---|---|---|
| 1.0 | 13 quarters | −13.8% | +3.7% |
| 0.8 | 7 | −5.8% | +1.4% |
| 0.6 | 4 | −1.5% | +0.3% |

The optimal window shortens as understanding falls, just as the fading decay does. E2's finding that rolling is worse than the current rule at low λ applies only to the fixed 13-quarter window.

## Net effect on the headline

These checks support the E2 headline. The value and best length of memory scale with understanding (λ), and this holds across ρ_b and both memory families.

R1 adds a policy-relevant qualification. Exploiting memory requires *knowing* the state of understanding and trust. A bank that must be robust to a wide range of beliefs gains little from memory. That makes measurement, the project's text and survey component, the complement of history-dependent policy, not a side topic.
