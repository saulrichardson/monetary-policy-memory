# E7: floor recessions at the Stage D evidence regions

**Files**
- Code: `src/communication_beliefs/regions.py`. Tests: `tests/communication/test_regions.py`. Figure: `figures/communication/e7_depth_sweep.png`, built by `scripts/communication_e7_figure.py`.
- Outputs:
  - `e7_region_episodes_gain{0.08,0.25}.csv`: 436 and 280 cases.
  - `e7_depth_sweep_gain0.08.csv`: 96 cases.

## Question

E6 compared the rules on average stationary performance. E7 asks whether that comparison holds in a rate-floor recession, where history-dependent policy is meant to matter most.

**Cases.** Every grid point inside a declared region (37 points) is run under:
- **Rules:**
  - the current-inflation rule tuned at that point (E6);
  - the fading-memory rule tuned at that point (E6);
  - the fading rule tuned for rational expectations, held fixed ("RE design").
- **Inheritance:** actual and shadow.
- **Declines:** 6 and 8 pp natural-rate declines, as in E4.
- **Learning gains:** .08 and .25.

**Checks on every case.**
- The E4 floor iteration.
- The mixed-integer existence and uniqueness search (Holden 2023).
- The 10% screen on |gap| or |π|, recorded as a flag.

**Depth sweep.** A further run solves 1–6 pp declines at eight points, under shadow inheritance.

## Engineering note

HiGHS stalled inside a primal heuristic (RENS) that ignores its time limit. The first run hung for 30 minutes on one case. Each search now runs in its own process with a hard limit of 6 × 60 + 60 s. A killed search is recorded as *inconclusive*, never as absence. One search was killed, an RE-design case at gain .08.

## Outcomes at 6 and 8 pp, g = .08

| Region | Rule | Solved | No equilibrium (proven) | Floor never ends |
|---|---|---:|---:|---:|
| Households (n = 60 current, 64 others) | current | 22 | 38 | – |
| | fading | 26 | 38 | – |
| | RE design | 25 | 6 | 32 (+1 search stalled) |
| Told directly (n = 60 current, 64 others) | current | 5 | 55 | – |
| | fading | 44 | 20 | – |
| | RE design | 44 | – | 20 |
| Professionals (n = 36) | current | 31 | 5 | – |
| | fading | 36 | – | – |
| | RE design | 36 | – | – |

Counts cover both inheritance types and both declines (4 cases per point). The current rule has no admissible stationary rule at (.2, 0), so it has one point fewer. The household and told-directly regions share four points at λ = .3.

"Floor never ends" means a candidate path exists inside the 120-quarter window, but the rate is still at the floor at the horizon end. There is no finite floor spell, so it is not a verified equilibrium.

## Findings

1. **Professionals: the memory result holds at the floor.**
   - Fading beats current in every solved case: median −16.7% under shadow inheritance (n = 18) and −65% under actual (n = 13).
   - The current rule has no equilibrium in 5 actual-inheritance cases.
   - The fixed RE design does slightly better than the locally tuned fading rule (−22% and −69%). Stationary tuning is not episode tuning.
   - At g = .25 the picture is the same: −18.7% and −60.6%.
2. **Households: large declines break the model.**
   - At 6–8 pp, the current and fading rules have no floor equilibrium in 38 of 60 (current) and 38 of 64 (fading) household cases. HiGHS proves this.
   - All but one of the 73 solved household cases fail the 10% screen: peak |gap| is 9.8–31.7 pp.
   - **Depth sweep:**
     - At (.2, .2), a 1 pp decline already costs 31–38, about what a 5–6 pp decline costs at professional beliefs (25–60).
     - At 5 pp there is no floor equilibrium under either rule.
     - At λ = 0 equilibria exist at every depth, but losses explode (7,600 at 6 pp).
3. **Households: memory helps where an equilibrium exists.**
   - At 6–8 pp the tuned fading rule beats current in all 11 paired household cases, by a median 2.3% (range −14% to 0%).
   - In moderate recessions the gain is larger:

     | (λ, λᵢ) | 1–2 pp | 3 pp | 4 pp |
     |---|---|---|---|
     | (.2, .2) | −18% | −29% | −41% |
     | (.3, .3) | −10% | −21% | −47% |
     | (.3, 0) | −56 to −57% | −57% | – |
     | (0, 0) | −5% | −5% | −2% |

   - At (.3, 0) and (.5, .2), fading keeps an equilibrium at declines where current has none.
   - This corrects the Stage D summary. The household fading rule is price-level-type (ρ ≈ 0, long memory), and E4's finding that such a rule does worse than current/shadow at the floor was at λ = 1 with low λᵢ. That finding does not carry over to the household region.
4. **The rule designed for rational expectations fails at household beliefs.**
   - Under shadow inheritance with g = .08, it either leaves the economy at the floor through the horizon (31 cases) or the search stalls (1).
   - Under actual inheritance it solves 25 cases, but its loss is higher than current's in 6 of 10 paired cases (median +13.7%).
   - A central bank that assumes rational expectations when households hold survey-level beliefs gets the worst of the three rules.
5. **Fast learning (g = .25).**
   - Only one household point admits a rule under the rate cap (E6). There, current and fading coincide (decay 0) and both solve.
   - In the told-directly region neither tuned rule has a floor equilibrium in any case. The RE design solves 9 cases, with losses around 20,000.
6. **Uniqueness.**
   - Professional region: every case is unique, except 3 multiple and 1 inconclusive for current and fading under actual inheritance.
   - Household solved cases: 61 unique, 5 multiple, 7 inconclusive.
   - As in E4, rankings under actual inheritance are conditional on the short-spell equilibrium that the iteration selects.

## Correction (December 9): small declines do not reach the floor

A check of `floor_quarters` in `e7_depth_sweep_gain0.08.csv` shows that in 1–2 pp declines the rate never reaches the floor at any sweep setting, apart from 2 quarters for the fading rule at (.3, 0) at 2 pp.
- **Where the floor first binds:** 3 pp at household-like settings, 5 pp at (.8, .8) and 6 pp at (1, 1).
- **What changes:** the "1 pp decline costs about what 5–6 pp costs professionals" comparison sets a household downturn with no floor against professional episodes where the floor does bind. The household amplification comes from beliefs, not the floor.
- **Household fading gains by depth:**
  - 1–2 pp declines are ordinary downturns: gains of 9.5–57%.
  - 3–4 pp declines, where the floor binds: gains of 14–57%.
  - At λ = 0: about 5% up to 3 pp, and 2% at 4 pp.
- The paper draft states this.

## What this changes

- **The stationary readout (E6) understated both the cost of household beliefs and the value of memory there.**
  - At household beliefs the model cannot absorb a recession larger than about 3–4 pp without leaving its valid range or losing an equilibrium.
  - In smaller recessions a price-level-type memory rule cuts losses by roughly 10–57% (about 5% at λ = 0).
- **The rule that pays at household beliefs is not the one designed for rational expectations,** which fails there.
- **Communication that moved households toward professional beliefs would matter far more than the choice of rule.** At 6 pp, losses fall from thousands to about 50.
  - This compares the model at different parameter values. It is not an estimate of what any communication achieves.

## Limits

- Episodes beyond the 10% screen lie outside the linear model's validity. Treat their losses as amplification indicators, not welfare numbers.
- Nonexistence is a property of this perfect-foresight floor model. It says the model has no path, not what the economy would do.
- The rules were tuned for stationary loss. Rules tuned for floor episodes were not computed.
- h = 0 throughout. Regime doubt (E5) was not combined with the region points.
