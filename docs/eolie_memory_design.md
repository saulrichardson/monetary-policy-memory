# Choosing the amount of memory

December 2, 2026. This extension preserves the published private-economy
equations, shock law, objective, and reference rate-level standard-deviation
cap. It removes the fixed twelve-quarter window and fixed 11/13 geometric
decay from the policy-design comparison. It does not refit the structural
model or claim that the selected policies describe historical Federal Reserve
behavior.

## Questions and design

1. Does averaging still improve on current-inflation policy when every family
   chooses its memory length as well as its response gains and inertia?
2. Does averaging's gain disappear when the allowed rate variation increases?
3. What cumulative output and price-level consequences accompany the lower
   quadratic stabilization loss?

Every candidate uses

    i_t = rho i_(t-1) + k_pi A_t + k_x x_t

with rho in [0,1], including the exact rate-increment endpoint. The rolling
window is enumerated over integers 1 through 25, and every window retunes rho
and both gains. The code extends the window domain to 48 if the upper end is
still improving or the selected window is near that boundary. No such
extension was required in the reported central comparison; the selected
window is 13 and the profile has turned upward before the boundary.

The reference cap is 3.132691728848797 annualized log percentage points.
The objective is unchanged:

    J = Var(400 pi) + Var(100 x) + 0.02 Var(400 i).

The cap frontier independently retunes all three families at multipliers
0.5, 0.75, 1, 1.25, 1.5, and 2 of this reference cap. It includes the same
25 rolling windows at every cap. The objective retains its rate-variance
penalty even when the explicit cap ceases to bind.

## Why geometric memory needed a new parameterization

An initial search bounded the normalized inflation coefficient at 8, then 16.
It selected those bounds while increasing geometric decay. That is an
artificial constraint on the economically relevant immediate response:

    A_t = (1-delta) pi_t + delta A_(t-1)
    chi = k_pi (1-delta).

We therefore solve in accumulated-history coordinates:

    h_t = pi_t + delta h_(t-1)
    i_t = rho i_(t-1) + chi h_t + k_x x_t.

For delta below one this is exactly the same policy family: A=(1-delta)h.
The finite coefficient chi avoids diverging normalized coefficients. At
delta=1, h is a cumulative price-level deviation. That endpoint is included
in the search and is independently checked for determinacy and stability;
it is a limiting policy, not an ordinary normalized average.

In machine-readable records `kind="accumulator"` means `k_pi=chi` and the
state obeys h_t=delta*h_(t-1)+pi_t. For `kind="geometric"`, `k_pi` multiplies
the normalized average. `gain_parameterization` makes that difference
explicit. All reported central inertia choices are snapped to exact rho=1
within 1e-10 and re-evaluated; raw optimizer histories are retained.

## Selected policies

| Signal | Memory choice | Inflation coefficient | Gap coefficient | J | Gain over current |
|---|---|---:|---:|---:|---:|
| Current inflation | No added average | k_pi=0.571667 | 0.106588 | 11.235497 | 0% |
| Rolling | 13 quarters, mean age 6q | k_pi=1.872482 | 0.156291 | 9.687558 | 13.7772% |
| Fading, bounded mean age | delta=12/13, mean age 12q | k_pi=2.682897 | 0.162341 | 9.430351 | 16.0665% |
| Fading, freely chosen decay | delta=0.99097345, mean age 109.8q | chi=0.187986 | 0.166034 | 9.340620 | 16.8651% |

Every central row chooses rho=1 and exhausts the same rate-level SD cap.
The long-memory optimum is interior in decay and finite immediate gains;
doubling gain domains leaves it unchanged. Its normalized coefficient is
about 20.83. It should be read as a design benchmark rather than evidence that
a central bank ought to average 27 years of inflation history. The bounded
alternative deliberately limits the normalized signal's mean age to twelve
quarters. It captures most of the gain: extending beyond that bound adds
only about 0.799 percentage point to the improvement over current inflation.
The mean-age restriction is a transparent design choice, not an estimated
behavioral fact.

Fixed original memories reproduce the earlier values: rolling twelve J is
9.692226 and fading delta=11/13 J is 9.655107. Allowing rolling length to
change yields little additional benefit, whereas geometric decay matters
more. Exact delta=1 has J=9.342602, slightly above the interior optimum.

## The budget experiment changes the interpretation

| Cap multiplier | Current J | Rolling gain | Bounded-fading gain | Free-fading gain |
|---|---:|---:|---:|---:|
| 0.5 | 13.873826 | 7.9176% | 9.2268% | 9.8064% |
| 0.75 | 12.277670 | 10.9735% | 12.7945% | 13.5174% |
| 1 | 11.235497 | 13.7772% | 16.0665% | 16.8651% |
| 1.25 | 10.572559 | 16.4238% | 19.1527% | 19.9957% |
| 1.5 | 10.187294 | 18.8583% | 21.9811% | 22.8453% |
| 2 | 9.990775 | 22.6744% | 26.3919% | 27.2485% |

Over this declared range, averaging's relative advantage grows as
the cap loosens. Thus the claim that averaging works *only because a scarce
rate-variance budget is reallocated* is too strong. The earlier shock
decomposition remains exact accounting, and expected response timing remains
an important mechanism, but its benefits persist and expand when the bank
can move rates more. At twice the cap, current-inflation policy does not use
its entire rate budget; rolling and both fading designs still do.

## Cumulative outcomes and the rolling-window exit

For the same one-source-SD markup innovation:

| Signal | Cumulative output gap, pp-quarters | Final price-level change | Rate-change SD |
|---|---:|---:|---:|
| Current | -4.316202 | 0.804760% | 1.410943 |
| Rolling 13 | -4.644623 | 0.387674% | 1.253919 |
| Bounded fading | -4.768658 | 0.288550% | 1.282867 |
| Free fading | -5.001887 | 0.039878% | 1.282408 |

Cumulative outcomes use the exact stable resolvent H(I-T)^(-1)B, rather than
an arbitrarily truncated impulse path. The bounded fading rule's cumulative
output-gap shortfall is approximately 10.48% larger than current inflation's,
while it lowers stationary quadratic stabilization loss by 16.07%. The two
statistics measure different trade-offs. A conventional sacrifice ratio is
not reported: all rules ultimately return inflation to the same target after
this temporary shock, so a permanent-disinflation denominator is unsuitable.

The new path figure shows inflation, output gap, expected real rates, and the
price level directly. On markup-only paths the natural-rate disturbance is
zero, so i_t-E_t pi_(t+1) is also the real-rate gap driving demand.

Rolling policy produces a mechanical window-exit effect. For rho=1, at the
date n when the first inflation observation leaves an n-quarter window,

    Delta^2 i_n = k_pi*(pi_n-pi_0)/n + k_x*(x_n-x_(n-1)).

For the selected n=13 rule, the exiting observation contributes -0.251740
annualized pp, the entering observation +0.009125, and the output-gap change
+0.043420, summing to a -0.199194 change in the rate increment. The rate peaks
at quarter 12; the output gap later overshoots to +0.06214% in quarter 16.
Across windows 8, 10, 12, 13, 15, and 17, the rate peak moves with n-1.
The statement concerns the initial *inflation observation*, not disappearance
of the persistent underlying shock. This is a transparent accounting
decomposition; it does not identify separate causal effects of holding
endogenous components fixed.

## Numerical evidence and reproduction

The search starts from a deterministic feasible grid at multiple inertia
values and uses constrained multistart optimization. Selected central
policies and the practical fading policy receive independent seeded
differential-evolution searches followed by constrained polishing. The central
expanded-gain-domain checks agree. For the frontier, the code expands the
common gain domain whenever any profiled rolling point or selected family
hits an upper bound, and reruns the full profile. This requires one doubling
at 1.5 times the cap and two at twice the cap. All final profiled points are
interior in their gain bounds. These are numerical best-found policy designs
within declared families, not certified global optima over all possible
monetary policies.

Sixteen tests verify recovery of the source solver, recovery of the prior
increment-rule implementation, zero-memory nesting at both finite and unit
inertia, arbitrary-decay private and policy equations, current-policy
optimization, exact normalized/accumulated-state equivalence, and the
stationary cumulative-price-level endpoint. Window-exit accounting residuals
are below 5.5e-16 in displayed units. The benchmark run took approximately
29 seconds with numerical-library thread counts fixed at one.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
      uv run python -m eolie.memory_design --root .

Primary files:

- `results/eolie_memory_design_selected.json`: selected and practical policy
  records, with optimizer histories.
- `results/eolie_memory_design_comparison.csv`: four manuscript rows.
- `results/eolie_memory_design_profiles.csv`: all 150 retuned rolling points.
- `results/eolie_memory_design_decay_profile.csv`: thirteen fixed-decay
  profiles, including the exact cumulative-price-level endpoint.
- `results/eolie_memory_design_cap_frontier.csv` and
  `eolie_memory_design_practical_frontier.csv`: six-cap comparisons.
- `results/eolie_memory_design_impulse_metrics.csv`: cumulative outcomes.
- `results/eolie_memory_design_window_exit.csv`: exact rolling-exit accounting.
- `results/eolie_memory_design_summary.json`: full search and domain checks.
- `figures/eolie_memory_design_frontier`, `..._decay`, and `..._paths`:
  publication figures in PDF and PNG.

Source: Eo and Lie's reconstructed equations documented elsewhere in this
project. The free-memory optimization, accumulated-state reparameterization,
budget frontier, and additional accounting are extensions of that retained
model, not separate empirical estimates.
