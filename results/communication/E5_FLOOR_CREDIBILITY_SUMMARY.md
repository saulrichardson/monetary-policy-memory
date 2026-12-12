# E5: regime abandonment inside rate-floor episodes (preliminary)

Produced December 8, 2026.

- **Code:** `communication_beliefs.credibility` (`HybridCredibilityEngine`)
- **Data:** `e5_floor_credibility_gain0.08.csv`
- **Figure:** `figures/communication/e5_floor_credibility.png`

## Design

This is the baseline credibility experiment run under hybrid beliefs.

**Policies.** The three `practical_selected` rules (current, 13-quarter rolling, fading), each with actual or shadow inheritance. Coefficients are frozen at their baseline values.

**Abandonment.**
- Between quarters, the announced rule is abandoned with probability *h* for the common fallback: the current rule with actual inheritance.
- Every switch date has its own floor-constrained branch.
- Model-consistent expectations average the surviving path and the next-quarter branch.
- The score is the **expected** 80-quarter loss over all realized switch dates.

**What carries over at the switch.** Physical shocks, the natural-rate disturbance and the implemented rate, as in the baseline, plus **learner beliefs**. Memory ledgers and shadow cuts are discarded.

**Grid.**
- λ, λᵢ ∈ {(1, 1), (.9, 1), (1, .9), (.9, .9), (.8, 1), (1, .8), (.8, .8)}
- h ∈ {0, .025, .05, .1, .2}
- depth 6 and 8 pp; g = .08.

**Verification.**
- **Exact nesting.** At λ = λᵢ = 1, all 18 checked baseline credibility entries are reproduced to ≤ 2e-16, for example fading/shadow 47.06, 85.66 and 239.83 at h = 0, .05 and .2.
- **Equation checks.** These are new and replace the baseline's rational-expectations ones:
  - the survival path and every branch satisfy the hybrid private equations, with learner beliefs rebuilt from outcomes, carried across the switch, and with mixture expectations;
  - max rule, inheritance, transitions and the reset.

  Largest residual 2.5e-14 over 337 converged trees.
- **Horizon.** Doubling the horizon to 320 quarters leaves expected losses identical in three spot checks.
- **Invariance.** Announcing the fallback itself gives losses invariant to *h* under hybrid beliefs (test).

## Results (shadow inheritance)

### 1. Doubt and disbelief in the rate path compound

With λ = 1 and depth 8, fading's expected loss:

| λᵢ | h = 0 | h = .05 | h = .2 | h = .2 / h = 0 |
|---|---|---|---|---|
| 1 | 47.1 | 85.7 | 239.8 | **5.1×** |
| .9 | 79.2 | 190.7 | 666.0 | **8.4×** |
| .8 | 128.5 | 409.5 | 1681.5 | **13.1×** |

At depth 6 the same ratios are 1.2×, 1.8× and 3.0×. With λ = λᵢ = .8 it is 6.0×.

**Interpretation.** The more people discount the announced path, the more of the recession's cost depends on promises being kept. Each increment of regime doubt then removes more of the support those promises give. A 10% shortfall in belief in the path multiplies the cost of a 20% quarterly abandonment hazard by about 1.6 (8.4/5.1).

### 2. Memory's edge shrinks as belief in the path falls

Fading against current at h = 0, depth 8:

| | λᵢ = 1 | λᵢ = .9 | λᵢ = .8 | λ = .9 (λᵢ = 1) | λ = .8 (λᵢ = 1) |
|---|---|---|---|---|---|
| Fading vs current | −13.9% | −8.1% | −2.5% | −15.8% | −16.3% |

At depth 6 and h = 0, fading keeps a −14 to −25% edge at every belief point. By h = .2 this narrows to −6 to −12%.

Under imperfect understanding (λ < 1, λᵢ = 1), memory keeps its full relative edge in these frozen-policy episodes. Under imperfect belief in the path, it loses it. This matches E4.

### 3. Existence fails in the hardest corner

At depth 8, no single-spell solution exists, or the iteration does not converge:
- for any (λ, λᵢ) with both below 1;
- for λ = .8, λᵢ = 1 once h ≥ .05.

That is 83 of 420 trees. Every depth-6 case solves.

Paths whose expected gap trough exceeds −10% appear only at depth 8 with λᵢ ≤ .9 and h ≥ .1. Treat them as amplification indicators.

## Caveats

- Frozen baseline coefficients; there is no re-optimization under doubt.
- One fallback, which itself has no solution at some imperfect-belief points. That is the main source of the failures above.
- Deterministic episodes; learner beliefs start at steady state.
- Multi-spell equilibria have not been searched.

## Contribution to the project answer

Regime credibility (h) and belief in the announced path (λᵢ) are complements at the floor, not separate risks. Communication that raises belief in the path also cuts the damage done by doubt about whether the regime will last. Understanding (λ) mainly governs how much memory adds when the regime is believed.
