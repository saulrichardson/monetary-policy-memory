# What policy remembers while the rate is constrained

## Question and controlled comparison

Does explicit inflation averaging still improve the floor experiment when
the current-inflation comparator also keeps a record of the rate cuts it
wanted to implement? This experiment changes one commitment convention,
holding private equations, gains, disturbance paths, and the score fixed.

For feedback `g[t] = k_pi*A[t] + k_x*x[t]`, compare:

- Actual inheritance: `j[t] = rho*i[t-1] + g[t]`,
  `i[t] = max(floor,j[t])`.
- Shadow inheritance: `j[t] = rho*j[t-1] + g[t]`,
  `i[t] = max(floor,j[t])`.

The notional `j` is the desired rate evaluated on the constrained equilibrium,
not the rate from a separately solved unconstrained economy. Under shadow
inheritance the desired rate is carried forward even when it is negative in
nominal levels. This is a different makeup commitment, not a numerical fix.
At `rho=1`, its ledger equals the cumulative sum of feedback. Actual
inheritance discards unimplemented cuts; it does not erase every economic
state or the information in explicit inflation averages.

Nakata and Tanaka (2016), *Equilibrium Yield Curves and the Interest Rate
Lower Bound*, p. 8, footnote 5 explicitly distinguish lagged shadow rates
from lagged actual rates and the stronger history dependence of the former:
<https://www.federalreserve.gov/econresdata/feds/2016/files/2016085pap.pdf>.
The regime iteration uses the piecewise-equilibrium approach of Guerrieri
and Iacoviello (2015), DOI 10.1016/j.jmoneco.2014.08.005.

## Equations and terminal continuation

Internal rates are quarterly log deviations; the zero nominal bound is
`log(beta)`. Add `-400*log(beta)=3.922...` to displayed rate deviations to
obtain nominal-rate levels. Every rule receives `d[0]=-D/400` and
`d[t+1]=r_d*d[t]` in the IS equation. The AR disturbance is an explicit state.
Its future tail therefore continues exactly; it is not shut off at the
computational horizon.

The descriptor contains shocks, the lagged actual or shadow rate, inflation
history, the added natural-rate state, and the three jump variables. For
actual inheritance the rate-state transition selects the implemented rate.
For shadow inheritance it selects the feedback prescription. Outside a
binding regime the two prescriptions coincide, so their stable linear
graphs represent the same unconstrained economy. A QZ solution supplies the
stable terminal graph, and the stacked solve replaces each binding policy
row with `i[t]=floor`. Regimes are updated until all max conditions hold.

The solver also accepts `kind='accumulator'`, meaning
`h[t]=decay*h[t-1]+pi[t]` and inflation feedback `k_pi*h[t]`. Here `k_pi`
is the finite accumulated-signal gain, not the coefficient on a normalized
geometric average. For decay below one it equals the corresponding
normalized gain times `(1-decay)`. Decay one is supported if the resulting
equilibrium has a unique stable graph. The private equations do not change.

## Design and scores

The initial controlled comparison uses the exact increment policies in
`results/eolie_mechanism_closure.json`: current inflation, rolling twelve
quarters, and fading decay 11/13. All gains remain frozen at their
unconstrained optima. These are the policies used in the preceding draft.

The declared map covers `D=4,4.25,...,9` and `r_d=.88,.89,...,.97`:
210 scenarios per rule/convention, 1,260 equilibria in total. Each episode
scores the first eighty quarters using
`sum((400*pi)^2 + (100*x)^2 + .02*(400*i)^2)`.
This is a conditional episode score, not stationary welfare or an empirical
prediction. All paths are anticipated after the initial surprise. There
are no subsequent surprise innovations or policy retuning by episode.

The comparison CSV gives actual losses, each rule's amplification relative
to its own unconstrained episode, the best rule, and the percentage fading
advantage over rolling. A difference below one percent is labeled a near
tie. Amplification factors use different unconstrained denominators and
must not substitute for absolute cross-policy loss comparisons.

The outer stress grid contains very large responses. Charts hatch a cell
when any compared rule reaches absolute output gap above 10 log percent or
inflation above 10 annualized log percentage points within the scoring
horizon. This is a disclosure screen, not a certified bound on first-order
approximation error. Raw results remain in the machine-readable grid.

## Main controlled findings

At persistence .95:

| Decline | Inheritance | Current loss | Rolling loss | Fading loss |
|---|---|---:|---:|---:|
| 6 | Actual | 17.590 | 13.802 | 14.065 |
| 6 | Shadow | 17.464 | 13.754 | 13.513 |
| 8 | Actual | 356.577 | 193.091 | 130.358 |
| 8 | Shadow | 54.730 | 49.466 | 48.506 |

The severe-case fading advantage over rolling shrinks from 32.49% under
actual inheritance to 1.94% under shadow inheritance. Its advantage over
current inflation shrinks from 63.44% to 11.37%. Merely changing the current
rule's inheritance reduces its severe loss by 84.65%. Thus much of the
large severe-floor ranking gap comes from the policy commitment convention,
while a smaller averaging advantage remains in this controlled example.

The moderate reversal is also convention-dependent: rolling wins the
six-point actual-inheritance case, whereas fading wins the shadow case.
Across the map, fading beats rolling by more than 1% in 160 cells under
each convention. Rolling wins by more than 1% in 46 actual cells but only
18 shadow cells; near ties expand from 4 to 32. These counts describe the
declared grid, not probabilities of recessions.

Rate duration alone remains inadequate: in the severe example, shadow
inheritance keeps current/rolling/fading rates constrained for 13/18/16
quarters, versus 11/16/13 under actual inheritance, while lowering every
loss substantially. The expected real-rate gap and price-level paths show
the change in the recovery commitment directly.

## Verification and reproducibility

### Newly selected memory lengths

The primary revision repeats the full map with the practical policies in
`results/eolie_memory_design_selected.json`, key `practical_selected`.
All families were separately tuned with mean inflation-signal age at most
twelve quarters. The selected rolling window is thirteen quarters; fading
decay is 12/13. This is a mean-age limit, not a requirement that a fading
filter assign zero weight to observations older than twelve quarters.

| Decline | Inheritance | Current loss | Rolling 13 loss | Practical fading loss |
|---|---|---:|---:|---:|
| 6 | Actual | 17.590 | 13.781 | 13.391 |
| 6 | Shadow | 17.464 | 13.743 | 13.125 |
| 8 | Actual | 356.577 | 170.225 | 84.831 |
| 8 | Shadow | 54.730 | 49.258 | 47.058 |

For the severe example, fading's advantage over rolling falls from 50.17%
to 4.47% after switching both policies to shadow inheritance; its advantage
over current falls from 76.21% to 14.02%. Shadow inheritance reduces each
family's loss by 84.65% (current), 71.06% (rolling), and 44.53% (fading).
The practical fading rule wins both six-point examples, so the earlier
moderate reversal is not retained as a general headline.

In the newly selected policies' map, actual inheritance gives fading 171
wins above the 1% threshold, rolling 30, and nine near ties. Shadow
inheritance gives fading 208 wins and two near ties; rolling has none.
Twenty-three actual-inheritance cells meet the large-response screen;
no shadow-inheritance cell does. These are scenario counts, not estimated
occurrence frequencies or probability statements.

The unrestricted long-memory sensitivity uses the `selected` key from the
same file. Its accumulated-signal decay is about .99097345 (mean age about
109.8 quarters). All twelve representative cases converge. At D=8 and
persistence .95 its loss is 61.759 with actual inheritance and 45.583 with
shadow inheritance. Relative to practical fading, these are gains of
27.20% and 3.13%. The long-memory gain therefore also depends substantially
on how policy remembers unimplemented accommodation.

The additional practical map contains 1,260 converged solutions, maximum
direct residual 8.44e-15, and zero first-eighty-quarter difference when the
checked horizons double. The unrestricted representative sensitivity has
twelve converged solutions, maximum residual 2.78e-15, and zero recorded
horizon difference. Altogether this extension produces 2,532 accepted
episodes across the original map, practical map, and long-memory checks.

### Computational checks

- All 1,260 fixed-memory equilibria converge. Maximum direct equation or
  stable-graph residual is 6.22e-15.
- The solution checks the IS and Phillips equations from their economic
  coefficients, computes the feedback statistic directly, checks the max
  rule, inherited-rate transition, all other state transitions, and the
  initial state. It does not accept the active-set mask as verification.
- The continuation is checked for further binding over 2,000 quarters.
- Doubling the solve horizon from 160 to 320 gives maximum first-80-quarter
  difference 7.59e-17 displayed points across the twelve representative
  cases and six outer-corner cases.
- Independent recovery tests compare the actual convention with the
  previously implemented floor solver, which uses a separately specified
  deterministic forcing path. Off-bound conventions agree; zero inertia
  eliminates their difference; the shadow ledger matches cumulative
  feedback. Rescaled geometric and accumulator representations agree.
- Failed solutions cannot be assigned economic scores. The grid retains
  status fields and would display unresolved comparisons rather than
  silently selecting a successful competitor.
- Seventeen focused tests cover the economic and numerical distinctions,
  including the rescaled accumulated-signal implementation.

Run `OPENBLAS_NUM_THREADS=1 uv run python -m eolie.shadow_floor --root .`.
The complete new runs are:

```sh
OPENBLAS_NUM_THREADS=1 uv run python -m eolie.shadow_floor --root .
OPENBLAS_NUM_THREADS=1 uv run python -m eolie.shadow_floor --root . --policies results/eolie_memory_design_selected.json --selection practical_selected --suffix practical
OPENBLAS_NUM_THREADS=1 uv run python -m eolie.shadow_floor --root . --policies results/eolie_memory_design_selected.json --suffix long_memory --representatives-only
```

Outputs are `results/eolie_shadow_*` and `figures/eolie_shadow_*`. The
primary new figure files are `eolie_shadow_practical_map.pdf` and
`eolie_shadow_practical_paths.pdf`; matching PNG previews are included.
Original fixed-memory outputs omit `practical_`; the unrestricted
representative files use `long_memory_`. Tests are in
`tests/test_eolie_shadow_floor.py`.
