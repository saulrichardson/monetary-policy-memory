# Policy memory when the promise may be abandoned

## The controlled experiment

The central policies were optimized under full credibility. This extension
keeps their coefficients fixed and asks what happens when households and
firms believe the announced rule may be abandoned. It uses the existing
severe natural-rate decline, `d[0] = -8/400`, with persistence `.95`, and the
same eighty-quarter score. This isolates credibility rather than mixing it
with a new policy optimization.

The announced rule operates at quarter zero. Between each pair of quarters,
an independent draw permanently switches policy to a specified common
fallback with probability `h`. The fallback is the already optimized
current-inflation rule with **actual-rate inheritance**. At switching, the
physical disturbances persist and the implemented rate is inherited. Extra
inflation histories and unimplemented shadow-rate cuts are discarded. Once
in the fallback, the economy remains there. The fallback is a rule, not an
optimal discretionary equilibrium. It is held fixed across all comparisons.

This structure borrows the probabilistic-reneging mechanism from
[Bodenstein, Hebden, and Nunes (2010), IFDP 1001](https://www.federalreserve.gov/pubs/ifdp/2010/1001/ifdp1001.htm).
Their household and firm expectations explicitly weight continued promises
and future repudiation; their optimal reoptimization problem is different
from the fixed-rule exercise here. A closely related illustrative constant
5% quarterly switching hazard appears in the
[Bank of England's 2022 technical appendix to Broadbent's *Reliable partners*](https://www.bankofengland.co.uk/-/media/boe/files/speech/2022/march/reliable-partners-ben-broadbent-technical-appendix.pdf).
That example motivates an interpretable sensitivity point, not an empirical
estimate of Federal Reserve credibility.

The declared final grid is `h = 0, .01, .025, .05, .10, .20, .30, .50, 1`.
The upper extension makes the erosion and guaranteed-switch endpoint visible.
A 5% quarterly hazard gives survival probabilities of 81.45% after one year
and 66.34% after two; at 20% these are 40.96% and 16.78%. No hazard is fitted
to historical outcomes.

## Why this is a model of credibility, not a benefit haircut

Write `S` for a surviving announced rule and `B` for the absorbing fallback.
The surviving node at time `t` has one possible surviving successor and one
possible abandoning successor. For `z` equal to inflation or output gap,

    E_t z_(t+1) = (1-h) z^S_(t+1) + h z^B_(t+1 | abandon after t).

These expectations enter the actual private equations:

    a [x^S_t - E_t x_(t+1)] + i^S_t - E_t pi_(t+1) = r^n_t,
    pi^S_t = beta E_t pi_(t+1) + kappa x^S_t + markup_loading * u_t.

The announced bank still uses its selected current, rolling, or fading
signal and its selected actual or shadow inheritance convention. Its desired
rate is constrained by the same zero nominal floor. Each abandoning successor
starts from the **implemented** `i^S_t`, solves the fallback rule at its own
future states, and has its own endogenously determined binding-floor dates.
If abandonment occurs later, the initial fallback state changes because the
surviving economy has evolved differently. The model therefore solves a tree
of different fallback paths; it does not average the original credible path
and a baseline recession after the fact.

For a surviving state-and-jump vector `w_t`, the reset map `R` sets

    fallback shocks_(t+1) = diag(rho_z, rho_g, rho_m) * shocks_t,
    fallback lag_rate_(t+1) = implemented i_t,
    fallback natural_rate_(t+1) = .95 * natural_rate_t.

There is no reset of the realized economy. Only the policy's extra ledgers
are abandoned.

## Numerical solution and continuation

There is one surviving spine and one absorbing branch per possible switch
date. For any proposed floor mask, a fallback branch is affine in its initial
state, `w^B = L b_initial + c`. The solver substitutes its first jump variables
into the surviving IS and Phillips equations, solves the surviving stacked
system, recovers all fallback branches, and updates **both** sets of floor
masks until every max rule holds. This affine elimination is algebraically
equivalent to solving the full scenario tree, while avoiding a large repeated
factorization. The test suite independently constructs and solves that full
tree for a representative case.

The terminal continuation also includes hazard. Let `F_B` be the fallback's
unconstrained stable graph and `M_j` select next-quarter jumps in the private
equations. In the nonbinding surviving descriptor,

    N_survival_lower = N_original_lower - h M_j F_B R,
    M_survival_lower = (1-h) M_original_lower.

Conditional surviving state transitions remain unchanged. A QZ decomposition
then finds the stable graph for this modified system. Thus risk is not
switched off at the numerical horizon. Fallback branches retain their own
exact stable graph. Survival and fallback continuations are checked for
renewed binding, and the solve horizon is doubled for representative hazard
values, including both endpoints.

The primary solve uses 160 quarters; each absorbing branch also has 160
quarters before its stable continuation. The score covers the first eighty
calendar quarters. No further surprise macroeconomic shocks arrive after the
initial decline; policy abandonment is the only remaining random event.

## Conditional paths and ex-ante outcomes are different objects

The path conditional on no abandonment is useful for seeing how *doubt
alone* changes today's recession and a bank's eventual response. It is not
the expected realized path. A branch switching at date `j >= 1` has
probability `h (1-h)^(j-1)`; no switch before the final scoring quarter has
probability `(1-h)^79`. These probabilities sum to one.

The primary score averages the realized eighty-quarter quadratic loss across
those paths. It does **not** square the average path, which would omit the
variation created by uncertain abandonment. Expected troughs average each
realization's trough, rather than taking the minimum of the dated expected
path. Expected floor duration is the probability-weighted count of quarters
at zero. Output-contraction duration counts quarters with an output gap below
`-0.1%`; this avoids treating tiny numerical tails as economically meaningful
recessions. Cumulative output shortfall sums negative output gaps before
averaging realizations; positive overshoots do not cancel earlier shortfalls.
At `h=1`, surviving-path metrics beyond the initial quarter are undefined and
are not reported; the expected realized path is fully defined.

## Main findings

Expected episode loss, with all policy coefficients frozen:

| Quarterly abandonment risk | Current / actual | Fading / actual | Current / shadow | Rolling / shadow | Fading / shadow |
|---:|---:|---:|---:|---:|---:|
| 0% | 356.58 | 84.83 | 54.73 | 49.26 | 47.06 |
| 5% | 356.58 | 137.24 | 95.45 | 89.28 | 85.66 |
| 10% | 356.58 | 193.69 | 143.30 | 135.12 | 130.37 |
| 20% | 356.58 | 294.60 | 253.47 | 245.72 | 239.83 |
| 30% | 356.58 | 344.33 | 335.51 | 333.95 | 332.72 |
| 50% | 356.58 | 356.48 | 356.47 | 356.47 | 356.47 |
| 100% | 356.58 | 356.58 | 356.58 | 356.58 | 356.58 |

The current/actual comparator is invariant: switching to the identical rule
changes nothing. This is both an economic control and a stringent numerical
check. At a guaranteed switch next quarter, all six policies also coincide
in this severe case: they implement zero initially and inherit the same
actual rate under the common fallback from quarter one onward.

The benefit erodes well before actual abandonment. For fading with shadow
inheritance, the **initial** output gap is `-3.67%` under full credibility,
`-4.38%` at 5% quarterly risk, `-5.20%` at 10%, and `-6.95%` at 20%.
Expectations of weaker future accommodation raise the real-rate burden now.
Its expected realized loss rises from 47.06 to 85.66 at 5% risk, an increase
of about 82%. Expected loss remains below the common current/actual fallback,
but the reduction shrinks from 86.80% to 75.98%, 63.44%, and 32.74% at
0%, 5%, 10%, and 20% risk respectively. At 30% risk only a 6.69% reduction
remains; at 50% it is below 0.03%.

The extra inflation filter still contributes relative to the stronger,
shadow-inheriting current-inflation comparator, but less as credibility falls:
fading's expected-loss advantage is 14.02%, 10.26%, 9.02%, 5.38%, and 0.83%
at 0%, 5%, 10%, 20%, and 30% quarterly risk. The benefit of shadow inheritance
*within the fading family* likewise shrinks from 44.53% to 37.59%, 32.69%,
18.59%, and 3.37%. These are separate comparisons: one evaluates the inflation
filter, the other the preservation of unimplemented cuts.

For fading/shadow, expected trough inflation falls from `-2.44` annualized
percentage points at full credibility to `-3.83` at 5% risk and `-7.37` at
20%; expected output-gap troughs deepen from `-3.67%` to `-4.51%` and
`-6.95%`. Expected contraction duration rises from 7 quarters to 9.91 and
11.32 quarters, while expected cumulative output shortfall rises from 11.20
to 15.31 and 26.61 percentage-point quarters.

An apparent paradox is informative: conditional on survival, fading/shadow
stays at zero for 17, 18, and 23 quarters at 0%, 5%, and 20% risk. Nevertheless,
its expected realized floor duration falls from 17 to 13.83 and 11.40 because
abandonment can truncate the promise. A longer conditional zero-rate path is
therefore not evidence of stronger effective stimulus. Conditional and
expected losses can also rank policies differently: in the 20% case,
fading/shadow's conditional-survival loss slightly exceeds current/shadow's,
although its **ex-ante expected** loss is lower. Credibility conclusions
should use a declared outcome rather than silently alternating these scores.

## What can be claimed

This is a conditional mechanism experiment. In this economy, uncertainty
about whether policy will preserve its promised accommodation sharply weakens
the recession protection of history-dependent rules, even before a promise
is broken. The result is not obtained by scaling a fully credible benefit.
Additional fading inflation memory retains an advantage at moderate hazards
against a comparator that already remembers rates, but its gain is small
when the promise is unlikely to survive the recession.

Neither the hazard nor the fallback is estimated from actual Fed behavior.
Changing the alternative policy, making reneging state dependent, allowing
credibility to recover, or adding future macroeconomic innovations would
change the experiment. The practical rules are tuned for the stationary,
fully credible economy, not for each hazard or this single recession.
Retuning would answer a separate design question; this first pass measures
the vulnerability of the existing promises. The local structural model and
its existing historical forecasting limitations also continue to apply.

## Verification and artifacts

The expanded grid contains 54 equilibria; every case converges. Thirty
160-versus-320-quarter comparisons cover hazards 0%, 5%, 20%, 50%, and 100%
for every family/inheritance pair. Direct checks include the hazard-weighted
IS and Phillips equations, each branch's private equations, both rate max
rules, state transitions, actual-rate resets, and the hazard-consistent
terminal graph. The maximum economic-equation residual is below `4e-14` in
internal quarterly-log units, and the compared first-eighty-quarter paths
agree to below `3e-15` displayed points.

The tests include exact zero-hazard recovery of the separate floor solver,
identical-fallback invariance, a 52,000-variable independent full-tree solve,
actual-rate rather than shadow-rate resetting, explicit probability-weighted
loss reconstruction, guaranteed-switch recovery, unconstrained-tail recovery,
horizon doubling, and failure rejection. Original results are retained rather
than replacing any preceding full-credibility experiment.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python -m eolie.credibility --root .
OPENBLAS_NUM_THREADS=1 uv run pytest -q tests/test_eolie_credibility.py
```

Primary outputs:

- `results/eolie_credibility_summary.json`: policy records, assumptions, results, comparisons, checks.
- `results/eolie_credibility_grid.csv`: all conditional and ex-ante metrics and diagnostics.
- `results/eolie_credibility_comparisons.csv`: memory-shape and inheritance comparisons.
- `results/eolie_credibility_paths.csv`: survival and dated expected paths.
- `results/eolie_credibility_horizon.csv`: paired horizon checks.
- `figures/eolie_credibility_sensitivity.pdf`: erosion of the expected benefit and initial output gap.
- `figures/eolie_credibility_paths.pdf`: survival-conditional inflation, output, and rates.
