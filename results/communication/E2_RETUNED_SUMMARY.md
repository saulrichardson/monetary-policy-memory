# E2: memory rules retuned for boundedly rational beliefs (preliminary)

Produced December 8, 2026.

- **Run:** `uv run python -m communication_beliefs.experiments e2`
- **Data:** `e2_retuned_gain0.08.csv`, `e2_retuned_gain0.25.csv`
- **Figure:** `figures/communication/e2_retuned_memory_value.png`

## Design

At each belief point, each family is re-optimized over its inertia, its inflation and output-gap gains and, for fading, its decay.

**Constraints.** The baseline's common constraints apply: the rate-level SD cap (`eolie.tuning.RATE_CAP` = 3.133) and the impact-gain bounds.

**Families.**

| Family | Form | Nesting |
|---|---|---|
| current | current inflation | — |
| rolling | fixed 13-quarter window | not nested |
| fading | accumulator, decay free on [0, 1] | nests *current* at decay 0 and a price-level-type rule at decay 1 |

**Points.** λ ∈ {0, .25, .5, .6, .7, .8, .9, 1} with λᵢ = 1; λᵢ ∈ {.2, .4, .6, .8} with λ = 1; and λ = λᵢ ∈ {.4, .6, .8}. Gains g ∈ {.08, .25}, ρ_b = .95.

**Optimizer.** SLSQP with ten starts.

**Checks.**
- At λ = λᵢ = 1, retuning recovers the baseline selections exactly. Losses are 11.2355 / 9.6876 / 9.3406 with the same coefficients.
- A global differential-evolution search plus polish at six hard points (g = .08) found the same optima: (1, .4), (1, .6), (1, .2), (.6, .6), (.4, .4), (.6, 1).

## Results

### 1. Understanding (λ) governs the value of memory

With λᵢ = 1, here is how the retuned fading rule compares with the retuned current rule:

| λ | 1 | .9 | .8 | .7 | .6 | .5 | .25 | 0 |
|---|---|---|---|---|---|---|---|---|
| g = .08 | −16.9% | −11.7 | −7.1 | −3.8 | −1.7 | −0.7 | −0.1 | 0.0 |
| g = .25 | −16.9% | −14.1 | −10.4 | −6.2 | −2.6 | −1.2 | −0.1 | 0.0 |

The optimal fading decay falls almost one-for-one with λ: .99, .93, .86, .77, .67, .56, .37, .19 at g = .08. This closely mirrors Brassil–Gibbs–Ryan's target-criterion result that the optimal WAIT weight is about λ. That is independent corroboration, inside an instrument-rule economy, of the paper's mechanism.

**Interpretation.** History-dependence works through people who anticipate it. As fewer expectations are model-consistent, the best rule shortens its memory toward current-inflation targeting, and the payoff from memory goes to zero. It never goes negative, because fading nests the current rule.

### 2. Disbelief in the rate path changes the form of memory, not whether it pays

With λ = 1 and λᵢ falling, retuned fading still beats the current rule at every point. At g = .08 the advantage is −11.1, −4.2, −0.8 and −6.6% for λᵢ = .8, .6, .4 and .2; at g = .25 it is −7.8, −5.8, −14.7 and −21.3%.

The best rule switches regime:
- **High λᵢ:** full rate inertia (ρ = 1) with long fading memory.
- **Low λᵢ:** almost no rate inertia (ρ ≈ 0–.2) with decay = 1, i.e. a price-level-type target with no interest-rate smoothing.

When the announced path isn't believed, promising a smooth rate path buys little, but a price-level commitment still works through model-consistent inflation expectations. The dip in the middle (λᵢ ≈ .4–.6) is the crossover between the two regimes and was confirmed by global search.

### 3. A *fixed* 13-quarter rolling window does badly; a re-optimized window is close to fading

With the window held at 13 quarters, rolling never beats retuned fading. With λᵢ = 1 it is *worse than the current rule* once λ ≤ .7 (g = .08: +2.3 to +5.4%; g = .25: +1.8 to +9.9%). At λ = λᵢ = .6 and g = .25 it is +154%.

**Correction from robustness check R3.** Re-optimizing the window over 1–24 quarters reverses the "worse than current" result. The optimal window shortens with λ (13 → 7 → 4 quarters at λ = 1, .8, .6), mirroring the falling fading decay. The re-optimized rolling rule then beats the current rule (−13.8, −5.8, −1.5%) and trails fading by only 3.7, 1.4 and 0.3%.

The fragility belongs to a window *designed for rational expectations*, not to arithmetic averaging as such. Fading's advantage is that a single decay parameter adjusts smoothly.

### 4. Implementability fails when both are low and learning is fast

At g = .25 with λ = λᵢ = .4, **no rule in any family meets the rate-volatility cap**. At λ = λᵢ = .6 a feasible rule exists, but losses roughly double (current 33.8, fading 30.0). This is the instrument-rule analogue of BGR's condition B2: fast rate-learning combined with a low believing share limits which rate paths can be implemented.

### 5. Retuning matters more than the belief threshold suggested

In E1 (frozen gains), memory turned *harmful* below λ ≈ .75. Once rules are redesigned, fading never loses to the current rule; its gain just shrinks. Two reasons:
- Frozen long-memory rules are badly misdesigned for low λ.
- Frozen rules breach the rate cap when beliefs worsen (rate SD 3.2–3.7 against the cap of 3.13), so E1 compares rules at unequal rate volatility.

The E1 thresholds are the cost of *keeping* a rule designed for rational expectations when people are not rational. E2 measures the value of memory itself.

## Caveats

- These are stationary losses only. The zero floor, the abandonment hazard (h) and episode metrics are not included.
- ρ_b = .95 throughout. λ, λᵢ and g are varied, not estimated.
- The rolling window is fixed at 13 quarters and not re-optimized.
- The markup loading is held fixed across beliefs; see BGR_DERIVATION §3.
- Robust retuning over a declared belief range (BGR §5.2 style) is not yet done.

## Answer to the project question so far (model side)

**Memory pays in proportion to how many people form model-consistent expectations about inflation and output.** Its *form* depends on whether they believe the announced rate path. Communication that improves understanding raises the value of history-dependent policy steeply at high λ. At g = .08, memory's advantage over the current rule grows by about 3–5 percentage points per 0.1 of λ between λ = .7 and 1 (3.8 → 7.1 → 11.7 → 16.9%), and by less than 1 point per 0.1 below λ = .5.

Communication that only increases belief in the rate path matters most at intermediate λᵢ. There, the optimal policy is torn between rate-smoothing and price-level designs.
