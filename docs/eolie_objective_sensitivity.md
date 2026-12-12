# Which stabilization objective favors inflation memory?

December 3, 2026. This extension separates three questions: whether the
reference policies remain preferable when rescored, what policies a different
set of priorities would choose, and whether a lower quadratic score also
means less cumulative lost output. No private-equation parameter or shock
law is changed.

## What the weights mean and where they come from

The score is

\[
J(\lambda_x,\lambda_i)=\operatorname{Var}(400\pi_t)
+\lambda_x\operatorname{Var}(100x_t)
+\lambda_i\operatorname{Var}(400i_t).
\]

Inflation and the nominal interest rate are annualized log percentage-point
deviations; the output gap is a log percentage deviation from flexible-price
output. The rate penalty concerns **rate levels**, not quarterly rate changes.
In internal quarterly decimal-log units, dividing the whole score by
160,000 gives weights `1, lambda_x/16, lambda_i`. The units therefore matter:
one should not keep the same numerical weights after changing annualization.

The reference weights `(1, .02)` are the Williams (1999) pair adopted by
Eo and Lie, Section 3.4. Their alternative `(0.048, .077)` is attributed to
Woodford (2003); they also consider zero and doubled rate weights. The
retained accepted manuscript's physical pages 8–9 give the discussion,
formula, and Table 2. These are inherited **normative stabilization weights**,
not estimates of Federal Reserve preferences, and not coefficients derived
from a second-order welfare approximation for this project's economy.
The source's consumption-equivalent welfare calculation is separate.
[Eo and Lie (2020)](https://doi.org/10.1016/j.econlet.2020.109005).

At the reference weights, a one-percentage-point annualized inflation
fluctuation and a one-percent output-gap fluctuation enter symmetrically;
a one-percentage-point rate fluctuation receives only .02 times that weight.
This is a transparent benchmark rather than a claim that everyone should
share those priorities. Every candidate also obeys the common rate-level
SD cap of 3.13269173 annualized log percentage points.

## Declared experiments

1. **Fixed-policy rescoring.** Freeze the current, rolling-13, and bounded
   fading policies chosen at `(1, .02)`. Reweight their covariance components
   without resolving or retuning the policies: changing the evaluator's
   preferences alone does not change their equilibrium.
2. **Independent retuning.** At every weight pair choose rate persistence
   `rho` in `[0,1]`, both feedback gains, and memory. Rolling windows are
   enumerated from 1 through 25; fading's mean age is at most 12 quarters
   (`decay <= 12/13`). Thus both richer families contain current inflation.
   The cap, structure, and shock mixture are common across all families.
3. **Common markup episode.** Feed each selected policy the same one-source-SD
   markup innovation. Report peak contraction, cumulative *signed* output
   gap, cumulative *negative* output area, and duration. This conditional
   episode is distinct from the stationary full-shock-mixture objective.

The primary grid is `lambda_x={.25,.5,1,2,4}` crossed with
`lambda_i={0,.02,.1}`. It spans a sixteen-fold range of output priorities and
zero through five times the reference rate penalty. Four additional source
pairs are `(1,.04)`, `(.048,0)`, `(.048,.077)`, and `(.048,.154)`.
The separate rate-penalty stress point `(1,.25)` deliberately allows the
rate-volatility cap to become slack. These are sensitivity choices, not a
statistical confidence set for preferences.

## Fixed policies: the stationary ranking cannot reverse with ordinary positive weights

The reference covariance components are:

| Fixed rule | Inflation variance | Output-gap variance | Rate variance |
|---|---:|---:|---:|
| Current | 4.977962 | 6.061260 | 9.813757 |
| Rolling 13 | 4.293523 | 5.197760 | 9.813757 |
| Fading, mean age 12q | 4.085063 | 5.149013 | 9.813757 |

Fading reduces both inflation and output-gap variance, while all three use
the same binding rate cap. Consequently, merely choosing another
nonnegative output-variance weight cannot reverse their fixed stationary
ranking. The code solves the exact affine pairwise score differences and
suppresses only variance differences below `1e-7`, so numerical differences
at the binding rate cap do not create economically meaningless crossings
at astronomically large rate weights.

This is a stronger result than robustness at a handful of points. It does
**not** imply that fading improves every sensible cost criterion. A variance
penalizes a large deviation more than proportionally; a cumulative output
shortfall counts every period below potential, even if each deviation is
small. Their disagreement is a difference in the objective, not evidence
that the covariance accounting is wrong.

## Retuning changes the amount of memory and the size of its gain

At the reference rate penalty `.02`, independently retuned policies give:

| Output weight | Current J | Rolling J | Fading J | Rolling window | Fading gain over current |
|---|---:|---:|---:|---:|---:|
| .25 | 5.2833 | 4.6872 | 4.5187 | 10 | 14.47% |
| .5 | 7.6687 | 6.7003 | 6.4856 | 11 | 15.43% |
| 1 | 11.2355 | 9.6876 | 9.4304 | 13 | 16.07% |
| 2 | 16.1584 | 14.1284 | 13.8571 | 15 | 14.24% |
| 4 | 23.1522 | 21.0780 | 20.8337 | 17 | 10.01% |

These losses use different weights and must not be compared vertically as
if they measured the same objective. Within every primary-grid row, fading
is best, rolling is second, and current feedback is third. The preferred
rolling window becomes longer as output stability receives more weight;
fading selects its permitted mean-age limit throughout this grid. Both
families include current feedback, so a genuinely optimized richer family
cannot be intrinsically worse than current under the *same* objective and
constraints. Their precise mutual ranking remains a substantive result.

The machine-readable summary includes the source-alternative and slack-cap
rows, every selected rule, and all rolling-window profiles. The figure
shows the retuned gain and the conditional cumulative-output consequences
side by side rather than treating the latter as a footnote.

Across **all 20 weight pairs**, fading is best and rolling is second.
Fading's gain over current ranges from **9.69% to 20.45%**. All 60 selected
policies choose exact `rho=1`. The result also survives a slack rate cap:
at the source alternative `(.048,.154)`, current/rolling/fading rate SDs are
2.928/2.722/2.668, all below the cap, and fading improves loss by 14.64%.
At the separate `(1,.25)` stress point, their SDs are 2.793/3.014/3.048 and
fading improves loss by 12.99%. Thus the robustness statement is not limited
to cases in which every policy exhausts an identical variance allowance.

## A real trade-off: gentler initial contraction can mean more lost output

For the three fixed reference policies under the same markup innovation:

| Rule | Peak gap contraction (%) | Net signed gap (%-quarters) | Negative gap area (%-quarters) | Quarters below -0.01% |
|---|---:|---:|---:|---:|
| Current | .7667 | -4.3162 | 4.3162 | 15 |
| Rolling 13 | .5826 | -4.6446 | 4.9553 | 18 |
| Bounded fading | .6351 | -4.7687 | 4.7698 | 18 |

Fading's peak contraction is about 17% smaller than current feedback's, but
its cumulative below-potential area is about 10.5% larger. Rolling has the
gentlest peak yet the largest negative area. Its later positive overshoot
offsets about .3107 percentage-point quarters in the *signed* integral;
fading's positive offset is only about .0012. Therefore using the signed
integral alone makes rolling look better than fading on total output,
whereas counting all below-potential periods makes fading look better than
rolling. Neither statistic is hidden, and neither is labeled consumption
welfare. Duration counts all quarters below the stated threshold, which
need not be consecutive for an oscillating response.

Retuning to value output variance more reduces absolute cumulative losses,
but does not eliminate the distinction. At output weight 4 and rate weight
.02, current and fading negative areas are 1.7734 and 2.6988 %-quarters;
fading nevertheless improves the full-mixture stationary quadratic score
by 10.01%. The source shock mix and the type of cost both matter.

## A precise conditional ranking reversal

A separate, directly interpretable reversal occurs when rescoring the
**fixed** policies' response to the common markup shock. Integrated squared
responses are:

| Rule | Inflation energy | Output-gap energy | Rate energy |
|---|---:|---:|---:|
| Current | 4.449762 | 2.309896 | 3.660470 |
| Rolling 13 | 3.953695 | 2.116796 | .775956 |
| Bounded fading | 3.759348 | 2.163906 | .403498 |

At `lambda_i=.02`, fading minus rolling episode loss is exactly

\[
J^{markup}_{fade}-J^{markup}_{roll}
=-0.2017962263+0.0471104617\lambda_x.
\]

The ranking reverses at **`lambda_x = 4.2834695`**. Below that value, fading's
inflation and rate benefits dominate; above it, rolling's smaller squared
output response dominates. This comparison freezes the reference policies
and changes the evaluator's priorities for one disturbance. It is not a
claim about the optimizer after retuning to markup-only shocks, or a
reversal in the full-mixture stationary ranking.

## Numerical checks and reproducibility

The implementation uses feasible deterministic grids over gains and
multiple inertia values, constrained multistart polishing, and independent
seeded differential evolution followed by polishing for every selected
family. Every rolling point is inspected for an upper gain bound; any hit
expands the gain domain for all families at that weight pair. Current-policy
nesting candidates are retained explicitly. These searches provide numerical
best-found designs rather than a global-optimality theorem.

Signed cumulative responses use `H (I-T)^(-1) B`. Markup pulse quadratic
energies use the separate Lyapunov covariance from the markup loading alone;
the same quantity equals the infinite sum of squared impulse responses.
For cumulative negative area, a second Lyapunov equation yields a bound on
the remaining absolute output-path sum. The horizon doubles until that
bound is below `1e-8` percentage-point quarters. This avoids choosing a short
plot horizon that silently drops a lengthy recovery.

Tests compare the weighted score to independent observation-covariance
accounting, exact totals and energies to long explicit paths, overshoot
accounting to sign-reversed shocks, nested-family recovery, and the central
optimizer to the existing benchmark. Invalid weights are rejected.

The completed run has 60 selected policies and 500 rolling-window profile
points. Five preference pairs require one common gain-domain doubling;
none of the final profiles hits an upper gain bound. The largest selected
equilibrium residual is `8.44e-15`, the largest rate-cap excess is
`9.15e-10` displayed points (within solver tolerance), and the largest
remaining negative-area bound is `3.76e-9` %-quarters. All eleven tests pass.
Some differential-evolution checks use their full iteration budget; all
such candidates are followed by constrained polishing and compared with
the converged multistart results. Raw search outcomes are retained.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 uv run python -m eolie.objective_sensitivity --root .
uv run pytest -q tests/test_eolie_objective_sensitivity.py
```

`--resume` is an optional recovery mode for this module's partial optimizer
records; a normal run recomputes the complete comparison. Outputs are
`results/eolie_objective_fixed.csv`, `eolie_objective_retuned.csv`,
`eolie_objective_rolling_profiles.csv`, `eolie_objective_optimizer.json`,
and `eolie_objective_summary.json`. The figure is
`figures/eolie_objective_sensitivity.pdf` with a matching PNG preview.
