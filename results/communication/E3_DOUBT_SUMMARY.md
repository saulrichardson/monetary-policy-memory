# E3: doubt about the regime under boundedly rational beliefs (preliminary)

Produced December 8, 2026.

- **Code:** `communication_beliefs.doubt`
- **Data:** `e3_doubt_gain0.08.csv`, `e3_breakeven_hazard.csv`
- **Figure:** `figures/communication/e3_doubt_erosion.png`

## Design

Each quarter, model-consistent agents assign probability *h* to a permanent switch next quarter, from the announced rule to a common fallback. The fallback is the current-inflation rule retuned at the same beliefs.

**Expectations.** These follow the baseline credibility module's hazard-consistent continuation:

    E_t z_{t+1} = (1-h) z^S_{t+1} + h F_B R w_t

**What carries over at the switch (`R`).**
- Shocks continue.
- The implemented rate is inherited.
- **Learner states carry over**, because learners do not reset their beliefs.
- The announced rule's extra memory states are discarded.

**What it measures.** The stationary loss *conditional on survival* under perpetual doubt, i.e. the cost of doubt alone. Learners' forecasts do not depend on the regime, so doubt acts only through the model-consistent shares λ and λᵢ.

**Rules.** Coefficients are frozen at their h = 0 optima from E2 (g = .08, ρ_b = .95). This matches how the baseline credibility study froze gains.

**Checks (in `tests/communication/test_doubt.py`).**
- If the announced rule *is* the fallback, the loss is invariant to h to 12 digits.
- Rebuilt mixture expectations satisfy the unmodified private equations to ≤ 5e-14.
- h = 0 reproduces the plain solution.

## Results

Break-even quarterly hazard (the h at which the rule stops beating the fallback):

| λ | λᵢ | Fading | Rolling (13q) |
|---|---|---|---|
| 1.0 | 1.0 | **13.3%** (56.6% one-year survival) | 11.0% |
| 0.8 | 1.0 | 13.0% | 2.6% |
| 0.6 | 1.0 | 10.6% | — (never beats current) |
| 1.0 | 0.6 | **5.2%** (80.9% one-year survival) | 2.2% |
| 0.8 | 0.8 | 7.5% | 0.9% |

1. **Doubt erodes memory roughly linearly in h.** Fading's −16.9% advantage under full beliefs becomes −10.4% at h = 5% and turns positive near 13%.

2. **The two belief channels interact with doubt differently.**
   - **Less understanding** (lower λ) shrinks memory's gain but barely changes the break-even hazard (13.3% → 13.0% → 10.6%). Doubt and misunderstanding are roughly separate problems.
   - **Less belief in the rate path** (lower λᵢ) more than halves the break-even hazard (13.3% → 5.2%). The best rule at low λᵢ is the price-level type with no rate smoothing (E2). It relies entirely on model-consistent agents believing the price-level commitment will hold, so it is the most exposed to regime doubt.

3. **The rolling window is even more fragile.** At every imperfect-belief point its break-even hazard is ≤ 2.6%.

## Caveats

- Stationary and conditional on survival only. The ex-ante expected loss over an episode, including realized switches, needs the episode tree in `eolie.credibility`, which is not yet ported to the hybrid system.
- Coefficients are frozen at h = 0. Retuning under doubt would raise the break-even hazards.
- The perceived hazard is a modelling parameter, not an estimate. One fallback rule. The zero floor is not included.
