# Who needs to understand monetary policy's memory? Consolidated model results

December 8, 2026. Branch `research/communication-beliefs`. This note consolidates E1–E5 and the robustness checks for the paper's argument. Detailed write-ups: `E1_FROZEN_SUMMARY.md`, `E2_RETUNED_SUMMARY.md`, `ROBUSTNESS_SUMMARY.md`, `E3_DOUBT_SUMMARY.md`, `E4_FLOOR_SUMMARY.md`, `E5_FLOOR_CREDIBILITY_SUMMARY.md`.

Core figure: `figures/communication/core_model_results.png`, built by `scripts/communication_core_figure.py`.

## Question

When does a policy that remembers past inflation outperform a simpler policy? How much does that depend on people receiving, understanding and trusting its explanation?

## Model

**Economy.** The verified Eo–Lie economy, with nonseparable utility and source-specific pricing, and its memory rules. Beliefs follow Brassil, Gibbs and Ryan (RBA RDP 2025-02).

**Belief parameters.** The model separates three ways communication can fail:

| Parameter | Meaning | What it is not |
|---|---|---|
| λ | Weight on model-consistent inflation and output-gap forecasts: **understanding** policy's general-equilibrium implications, including its memory | — |
| λᵢ | Weight on the announced rate path in rate expectations: **receiving and believing** the path. Our extension, from BGR App. B.1 | — |
| h | Perceived quarterly hazard that the regime is abandoned for a current-inflation fallback: **trust that the regime survives** | — |
| g, ρ_b | How quickly, and how persistently, the remaining agents extrapolate outcomes | — |

These are mixture parameters of a representative decision maker. They are not measured population shares.

**Policy families.** Each family is tuned under the baseline's rate-volatility cap.
- **current:** current inflation with full rate persistence.
- **rolling:** an arithmetic window.
- **fading:** a geometric accumulator. It nests current at decay 0 and a price-level-type rule at decay 1.

**What was verified, before any new result was trusted.**
- **Published benchmark.** BGR Tables D1 and D2 reproduce from their equations (IT, WAIT, PLT and k-year AIT rows).
  - The printed 2- and 5-year AIT coefficients in D1 are not optimal within their family.
  - The authors' code could not be retrieved: the RBA site refused per-file extraction.
- **Our extension nests the baseline exactly.** At λ = λᵢ = 1 every new engine reproduces it to ≤ 1e-12:
  - stationary moments;
  - floor episodes: all six policy and inheritance pairs;
  - the abandonment-tree table: all 18 entries checked.
- **The model equations hold directly.** These checks don't reuse the solver's own matrices:
  - the quasi-differenced demand equation solves BGR's infinite-horizon IS curve (≤ 1e-14), with learned rate expectations included;
  - floor and abandonment paths satisfy the infinite-horizon or hybrid private equations, with learner beliefs rebuilt from realized outcomes (≤ 3e-14);
  - announcing the fallback itself makes losses invariant to h;
  - doubling the horizon changes nothing.
- **Tests.** 208 tests pass: the 158 baseline tests plus 50 new ones.

## Findings

### 1. Understanding governs how much memory is worth, and how long it should be (E2, R2, R3)

With rules retuned at each belief point and full belief in the path (λᵢ = 1), fading's stationary advantage over the current rule (g = .08) is:

| λ | 1 | .9 | .8 | .7 | .6 | .5 | .25 | 0 |
|---|---|---|---|---|---|---|---|---|
| Fading vs current | −16.9% | −11.7 | −7.1 | −3.8 | −1.7 | −0.7 | −0.1 | 0.0 |

- **The optimal memory shortens with λ.** The fading decay goes .99 → .93 → .86 → .77 → .67 → .56 → .37 → .19, closely tracking BGR's γ ≈ λ result. The re-optimized rolling window shortens the same way (13 → 7 → 4 quarters).
- **The pattern is robust.** It holds at g = .25 and for ρ_b ∈ {.90, .99}. At ρ_b = .99, a small gain persists at low λ.
- **Why.** History-dependence works through people who anticipate it. With fewer of them, the best rule converges to current-inflation targeting, and memory's payoff goes to zero.
- **Frozen rules are worse.** Keeping rules designed for rational expectations when people aren't rational (E1) is worse than losing the gain. The frozen rules turn harmful below λ ≈ .75 and breach the rate cap.

### 2. Belief in the rate path shapes the form of memory and its fragility (E2, E3)

**Form.** With λ = 1 and low λᵢ, the optimal fading rule drops interest-rate smoothing and becomes price-level-type (ρ ≈ 0, decay = 1). It still beats the current rule in stationary terms: −7 to −21% at g = .25. A global search confirmed these optima.

**Fragility to doubt.** The break-even quarterly abandonment hazard for fading (stationary, conditional on survival, E3):

| λ, λᵢ | 1, 1 | .8, 1 | .6, 1 | 1, .6 | .8, .8 |
|---|---|---|---|---|---|
| Break-even hazard | 13.3% | 13.0% | 10.6% | **5.2%** | 7.5% |

Lower understanding barely moves the threshold. Lower belief in the path more than halves it.

### 3. At the floor, belief in the rate path is decisive (E4)

In an 8 pp natural-rate recession with shadow-rate inheritance and λ = 1, loss for the current rule as λᵢ falls:

| λᵢ | 1 | .8 | .6 | .4 | .2 |
|---|---|---|---|---|---|
| Episode loss | 55 | 139 | 294 | 539 | 894 |

Below about λᵢ = .6, paths exceed the 10% screen on |gap| or |π|; treat them as amplification indicators. In stationary terms, the same range raises loss by only about 50%.

- **Shadow vs actual inheritance.** Shadow-rate inheritance matters more than memory form, and matters more the less rational people are.
- **Fading's floor advantage.** It tracks λ: −16.7% (λ = 1), −16.7% (.9), −13.1% (.8), −8.0% (.7), −3.6% (.6), about 0 by λ = .5.
- **Stationary-optimal is not episode-robust.** At low λᵢ, the stationary-optimal price-level-type rule does worse than current/shadow at the floor. The best average design and the best recession design diverge.

### 4. Regime doubt and disbelief in the path compound (E5)

This uses the full abandonment tree inside floor episodes, with learner beliefs carried across the switch. Expected loss multiplies from h = 0 to h = .2 by:

| λᵢ | 1 | .9 | .8 |
|---|---|---|---|
| Multiplier (fading/shadow, λ = 1, depth 8) | 5.1× | 8.4× | 13.1× |

Fading's relative edge shrinks with λᵢ (−13.9% → −8.1% → −2.5% at h = 0) but not with λ (−15.8% at λ = .9, −16.3% at .8).

Credibility of the regime and belief in the path are **complements**. Communication that raises λᵢ also reduces the damage regime doubt does.

### 5. Without measured beliefs, memory's advantage largely disappears (R1)

**Setup.** One rule must be robust over a declared belief range, with the rate cap holding at every point.

**Result.**
- Fading beats current by only 0.8–0.9% on average, against −5.5% for rules tuned to the true beliefs.
- Not knowing the beliefs costs 1.3–1.5 times more for fading than for current: mean regret 15.6–31.1% against 10.5–24.0%.

**Implication.** History-dependent policy is *information-hungry*. The value of measuring understanding and trust is highest exactly where memory is used. This is the model-side case for the project's text and survey measurement.

### 6. Some beliefs leave no equilibrium

With fast learning or severe recessions, and both λ and λᵢ below 1, no rule in the three families meets the rate cap (E2, g = .25, λ = λᵢ = .4). There is no perfect-foresight floor equilibrium with a single binding spell in:
- 23 of 180 E4 cases;
- 83 of 420 E5 trees, all at depth 8.

The iteration cycles: an assumed floor spell lifts the notional rate above the floor, and an assumed slack spell drops it below.

**Existence check (`E4_EXISTENCE_SUMMARY.md`).** A mixed-integer search following Holden (2023) allows any number of binding spells within 120 quarters.
- **In every E4 case where the iteration cycles, no floor equilibrium exists at all.** HiGHS proves this.
- **Where the iteration converges, its solution is an equilibrium.**
  - Under shadow inheritance it is always the only one.
  - Under actual inheritance with deep shocks and λ between .5 and .8, 12 cases also have a longer-spell equilibrium with much larger loss, which can reorder the rules. 34 cases could not be proven unique within the time limit.
- **E4's actual-inheritance rankings are therefore conditional on the short-spell equilibrium** that the iteration selects.
- E5 trees were not checked.

### 7. Where the evidence puts people (Stage D, E6)

Published surveys and experiments put households and firms at roughly λ, λᵢ ≤ .3, and professionals at .8–1. The regions were declared before the full (λ, λᵢ) surface was computed (`STAGE_D_SUMMARY.md`).
- **At household beliefs, the RE-designed memory rule does not pay.**
  - A price-level-type rule (ρ ≤ .3, decay .64–1) beats current by a median 4.3% at g = .08, and also at the floor where an equilibrium exists (E7).
  - At g = .25, 15 of 16 household points admit no rule under the rate cap.
- **The RE-style gain of 10% or more appears only at λ ≥ .8–.9 with λᵢ ≥ .8–1**, the professional region.
- **Raising λᵢ alone can remove memory's value.** At g = .08, for λᵢ ∈ [.5, .8] and λ ≤ .6, memory is worth at most 0.65%.
- **The best-rule loss differs about twofold between the household and professional regions** (19.8 vs 10.8). That gap is much larger than the gain from choosing memory within either.

### 8. At household beliefs, recessions break the model; memory still helps in small ones (E7)

These are floor episodes at every region point, with existence checked (`E7_REGION_EPISODES_SUMMARY.md`).
- **Professionals:** fading beats current in every solved case. The median is −16.7% under shadow and −65% under actual inheritance.
- **Households, 6–8 pp declines:** the tuned rules have no floor equilibrium in 38 of about 60 cases each. All but one of the 73 solved household cases fail the 10% screen.
- **Households, smaller declines:** a 1 pp decline already costs about what 5–6 pp costs at professional beliefs, and there is no equilibrium beyond about 4 pp. Where equilibria exist, the household fading rule never loses to current and beats it by up to 57% (median 2.3% at 6–8 pp; 10–57% at 1–3 pp declines when λ > 0). *Correction, December 9: 1–2 pp declines never reach the floor, which first binds at 3 pp at these settings (see the E7 summary).*
- **The RE-designed fading rule fails at household beliefs.** Under shadow inheritance the floor never ends; under actual inheritance it is worse than current in 6 of 10 paired cases.

## The answer so far (model side)

1. **Understanding (λ) sets the size of memory's payoff and the right memory length.** With the path believed (λᵢ = 1), there is little to gain below roughly λ = .5. With low λᵢ, a different, price-level-type rule gains, both in stationary terms and in floor recessions small enough to have an equilibrium (E7).
2. **Belief in the announced path (λᵢ) sets the form of the best rule and how fragile it is.** It decides whether promises work at the rate floor at all, and it amplifies regime doubt.
3. **Exploiting memory requires knowing λ and λᵢ.** A bank robust to wide uncertainty about them gains little.
4. **The evidence places households and firms well below those thresholds** (Stage D). The RE-designed memory rule pays only at professional-level beliefs. At household beliefs it fails at the floor, and the model cannot absorb a recession larger than about 4 pp (E7).

These are conditional mechanism results. The parameters are varied and bounded by published evidence, not estimated. Every threshold is a property of the model.

## What is not established

- **Point values for λ, λᵢ or h for any real population.** Stage D gives evidence-based *regions* for λ and λᵢ, not estimates. h has only a single-episode reference value (≈ .05 per quarter).
- **A link from text to beliefs.** LLM labels of all 220 statements now exist and pass their frozen V1–V4 checks (`results/communication/text/TEXT_VALIDATION_SUMMARY.md`). They measure what the Fed *wrote*:
  - Rate-path explicitness is usable as a series.
  - Policy memory is a single dated episode (September 2020–November 2021).
  - Guidance direction failed its market sign test.

  Nothing yet connects these labels to λ, λᵢ or h.
- **A causal effect of wording on beliefs, or of beliefs on outcomes.**
- **Episode-optimal rules or rules retuned under doubt.** The existence search covers E4, not E5 trees.
- **BGR imperfect-information Table 3.** It needs the authors' `.mod` files.

## Mapping to the text component

| Model object | Codebook construct (CODEBOOK.md) | What text can and cannot show |
|---|---|---|
| λᵢ | B: rate-path guidance (type, conditionality, timing) | Whether a path was *stated* and how explicitly. Not whether it was believed |
| λ | C: policy memory; D: mechanism explanation | Whether history-dependence and channels were *explained*. Not understood |
| h | Framework and commitment language | Commitment *wording*. Not perceived survival |

The model says which explanations matter most: rate-path explicitness and belief in it, above all at the floor. That should guide which codebook dimensions get the strictest LLM validation (V1–V5).
