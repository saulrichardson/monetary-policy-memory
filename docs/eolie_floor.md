# A rate floor in the Eo–Lie policy-memory experiment

## Question and experimental design

Does a rule selected for good stabilization in the unconstrained economy retain its advantage when nominal interest rates cannot fall below zero? The main comparison freezes the three policies selected by the independent full-tuning exercise. It changes the rate constraint and resolves private expectations; it does not optimize policies against a selected recession path.

The primary policies use the exact rate-increment endpoint, `rho=1`, with finite impact gains from `results/eolie_mechanism_closure.json`:

| Inflation signal | Inflation impact gain | Output impact gain |
|---|---:|---:|
| Current inflation | 0.57166657 | 0.10658776 |
| Rolling 12 quarters | 1.73397756 | 0.15564741 |
| Geometric, decay 11/13 | 1.52299997 | 0.15428923 |

The `rho<=0.995` policies from `results/eolie_tuned_selected.json` are retained as a boundary-sensitivity comparison. These coefficients were selected in the stationary unconstrained economy under the common rate-level volatility budget. They remain fixed in every constrained and unconstrained episode below.

## Equations, actual-rate inertia, and units

The private equations are unchanged except for an explicitly added deterministic natural-real-rate forcing `d_t`:

\[
a x_t=a x_{t+1}-(i_t-\pi_{t+1})+b_z z_t+b_g g_t+d_t,
\qquad
\pi_t=\beta\pi_{t+1}+\kappa x_t+b_u u_t.
\]

The source coefficients, measurement units, price-setting conventions, and definitions of the three inflation signals are those in `eolie_derivation.md`. There are no future surprise innovations in an episode. The initial source disturbance and the entire subsequent conditional path are learned at time zero, so the expectation terms equal the solved future values.

Policy is

\[
i_t^*=\rho i_{t-1}+k_\pi A_t+k_x x_t,
\qquad
i_t=\max(\underline i,i_t^*),
\qquad
\underline i=\log\beta=-\log(1.04)/4.
\]

Here `i[t-1]` is the **actual** previous rate. A negative unconstrained shadow rate is not accumulated while the actual rate remains at the floor. For an interior normalized rule, `k=(1-rho)*phi`; at `rho=1`, the finite impact gains define an increment rule directly. The source zero-inflation steady nominal rate is `-400 log(beta)=3.9220713` annualized log percentage points. Adding this constant to `400*i_t` gives the displayed actual nominal rate; the displayed floor is zero.

Inflation and interest-rate deviations are multiplied by 400; output gaps by 100. All comparative episode scores use the same first 80 quarters:

\[
L_{80}=\sum_{t=0}^{79}\left[(400\pi_t)^2+(100x_t)^2+0.02(400i_t)^2\right].
\]

This is a finite deterministic sum in the source criterion's units. It is not a stationary variance or an estimate of fully stochastic constrained welfare. Cumulative output gap is the signed sum of `100*x_t`, in percent-quarters, so positive later gaps offset some initial losses. Troughs and floor duration are reported separately.

## Piecewise solution and terminal handling

`src/eolie/floor.py` stacks the source state transitions, demand equation, pricing equation, and policy equation. A proposed binding set replaces only the applicable policy rows by `i_t=floor`. Solving that sparse system determines inflation, output, actual rates, and inherited memory states jointly. The notional rule evaluated on this new path determines the next binding set. Convergence requires consistent regime inequalities and the original max-rule equation, as well as the private equations and actual-rate state transition.

The terminal condition is the source model's exact unconstrained stable graph, evaluated at the endogenous state just beyond the solved horizon. It preserves inherited policy memory and the source shocks' continuing AR(1) paths. The endpoint is not forced to zero. The following 2,000 quarters of that continuation are checked for later floor violations.

The direct forcing is specified over the stacked horizon and set to zero afterward. Main calculations use 320 quarters; every persistent `.95` case is also solved for 640 quarters with its forcing continued. At 320 quarters, even the largest direct forcing is less than `7e-7` annualized percentage points. Extending to 640 changes the scored first-80-quarter paths by at most `4.17e-15` in displayed units. Thus the truncation is immaterial for the reported episodes.

The method follows the regime-switching logic of Guerrieri and Iacoviello's piecewise-linear approach, implemented here directly for this model rather than through their software. Their method distinguishes anticipated constraint duration from a simple clipping operation and excludes precautionary responses to future shocks that have not occurred. See [Guerrieri and Iacoviello, Federal Reserve working paper 2014-47](https://www.federalreserve.gov/pubs/feds/2014/201447/201447pap.pdf) and the [published 2015 article](https://doi.org/10.1016/j.jmoneco.2014.08.005).

## Declared scenarios

The main forcing is

\[
d_t=-\frac{D}{400}r_d^t,
\quad D\in\{2,4,6,8\},\quad r_d\in\{0.70,0.85,0.95\}.
\]

`D` is the initial annualized natural-rate decline in percentage points. Every policy receives the identical path. Persistence `.95` has a half-life of about 13.5 quarters, versus about 1.9 and 4.3 quarters for `.70` and `.85`. These are transparent stress scenarios, not fitted historical demand shocks. The large, persistent eight-point decline is a severe stress and generates outcomes for which the local approximation deserves particular caution. Each constrained path is paired with the identical unconstrained forcing to separate the floor's amplification from the original policy differences.

A separate source-scale audit applies negative government-spending innovations and positive/negative markup innovations of 1, 2, 3, and 4 source standard deviations, with source persistence unchanged. Spending shocks are log changes in government purchases, so three standard deviations means a large `-0.672` initial log disturbance. This should not be described as a typical recession. Markup shocks permit a comparison with an inflation disturbance rather than a pure demand contraction.

## Results

All 36 primary constrained policy/scenario combinations converge, along with their unconstrained counterparts. The 72 source-scale runs and 12 near-endpoint runs also converge: 156 recorded episodes in total. No cycling or terminal-rebinding failure occurred on this declared grid.

The floor does not bind for initial declines of 2–8 points at persistence `.70` or `.85`. At persistence `.95`, first contact occurs at about 5.974 points for current inflation, 5.936 for rolling averaging, and 5.765 for geometric averaging. These thresholds use the homogeneity of the unconstrained path before its first binding episode, not a fit to constrained losses.

For persistence `.95`:

| Initial decline | Rule | Unconstrained loss | Floor loss | Floor/free multiplier | Floor quarters | Inflation trough | Gap trough | Cumulative gap |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 6 pp | Current | 17.441 | 17.590 | 1.009 | 2 | -1.524 | -2.303 | -4.908 |
| 6 pp | Rolling | 13.727 | 13.802 | 1.005 | 2 | -1.105 | -2.129 | -3.590 |
| 6 pp | Geometric | 13.304 | 14.065 | 1.057 | 4 | -1.208 | -2.117 | -3.929 |
| 8 pp | Current | 31.007 | 356.577 | 11.500 | 11 | -9.367 | -8.322 | -31.520 |
| 8 pp | Rolling | 24.404 | 193.091 | 7.912 | 16 | -6.757 | -6.511 | -22.695 |
| 8 pp | Geometric | 23.652 | 130.358 | 5.512 | 13 | -5.389 | -5.572 | -17.968 |

Inflation troughs use annualized log percentage points, gaps percent, and cumulative gaps percent-quarters. Loss is the common 80-quarter sum.

At six points, the floor reverses the small unconstrained geometric advantage over rolling averaging. The geometric rule encounters the constraint earlier and for longer, increasing its loss by 5.72%, compared with 0.54% for rolling averaging. At eight points, the geometry changes materially: the geometric rule has 32.49% less loss than rolling averaging and much smaller inflation and output contractions. Its floor amplification is 5.51 times its own unconstrained loss, versus 7.91 for rolling and 11.50 for current inflation. The original unconstrained geometric advantage over rolling was only about 3.08% in this episode.

The mechanism is the interaction of expected policy and the real borrowing rate. When expected inflation falls while the nominal rate cannot fall further, the real rate becomes more restrictive; spending and inflation weaken further. Policy memory changes the anticipated path after the constraint releases. Floor duration alone is not a measure of damage: the current rule spends fewer quarters at zero than either averaging rule in the severe stress but produces the largest contraction. The full expected path and its effect on current private choices determine the outcome.

Using the selected `rho=.995` policies preserves the six-point ranking and severe-stress result. At six points, losses are 18.239/13.919/14.285 for current/rolling/geometric; at eight points they are 384.659/198.893/133.625. The exact endpoint slightly improves the numbers but does not create the reported ranking reversal.

In the source-scale audit, one- and two-SD spending contractions remain unconstrained; three-SD contractions bind for one quarter under the averaging rules; four-SD contractions bind for all three. Positive and negative markup shocks through four SDs remain unconstrained for all selected policies. The full audit, including every loss and trough, is retained in the metrics file.

## Verification, failure handling, and scope

The maximum equation residual across recorded runs is `2.09e-17`. Tests independently verify:

1. An inactive floor reproduces source state-space impulse responses for current, rolling, geometric, and highly inertial rules.
2. Demand and pricing equations hold directly on a binding episode, with actual-rate inertia and the max-rule inequalities.
3. A direct forcing path matching the source spending disturbance produces the same constrained inflation, gap, and rate outcomes.
4. Exact increment rules obey their independently reconstructed inflation averages and lagged actual rates.
5. Persistent direct-forcing solutions agree at 320 and 640 quarters.
6. Constrained private outcomes differ from the unconstrained outcomes, excluding a clipped-IRF implementation.
7. A deliberately insufficient two-quarter horizon is rejected because its terminal continuation would bind again.
8. Unverified or iteration-limited paths cannot be scored as equilibria.

An independent implementation further eliminates policy-history states, constructs a condensed three-variable path system, and solves a Fischer–Burmeister complementarity problem without using the active-set solver's binding mask. It reproduces all six representative six-/eight-point persistent cases. The largest difference is `2.66e-9` in displayed outcome units and `1.95e-7` in the finite episode score; all other score discrepancies are below `1e-11`. This check is recorded in `results/eolie_mechanism_floor_review.json`.

Regime cycling, exhausted iteration limits, nonfinite solutions, equation failures, and terminal rebinding produce explicit statuses. An algorithm failure is not automatically evidence of economic nonexistence. The method selects the path consistent with the specified stable terminal continuation; it does not prove global uniqueness of all nonlinear equilibria. No future-shock precautionary behavior, endogenous expectations of another recession, or stochastic policy optimization is included. The result is a controlled floor-extension mechanism study for frozen policies.

## Reproduction and artifacts

Run the tuning and mechanism modules first so their selected-policy files exist, then:

```sh
uv run python -m eolie.floor --root .
uv run pytest -q tests/test_eolie_floor.py
```

The policy input files and code dependencies are SHA-256 identified in `results/eolie_floor_summary.json`. Outputs are:

- `results/eolie_floor_metrics.csv`: every recorded constrained/free episode, solver diagnostics, and common-horizon metrics.
- `results/eolie_floor_paths.csv`: the main and near-endpoint paths through the scored horizon.
- `results/eolie_floor_paired.csv`: all 36 main floor/free loss comparisons.
- `results/eolie_floor_onset.csv`: initial natural-rate declines producing first contact.
- `results/eolie_floor_horizon.csv`: horizon-doubling checks.
- `results/eolie_floor_summary.json`: metadata, failures, numerical checks, and paper-ready results.
- `figures/eolie_floor_paths.pdf` and `.png`: moderate versus severe persistent episodes, including unconstrained paths.
- `figures/eolie_floor_grid.pdf` and `.png`: every main scenario's floor duration and loss amplification.

The science and source calibration in the core model and its existing result files are unchanged.
