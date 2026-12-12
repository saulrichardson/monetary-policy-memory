# Data-disciplined shock composition

## Question and design

Does the stabilization benefit of inflation memory survive when the sizes of
the economic disturbances are informed by observations? This experiment
estimates a deliberately small part of the source model: the three innovation
standard deviations. Household/firm coefficients, disturbance persistence,
and the historical current-inflation policy remain fixed. It does not impose
the optimized counterfactual policy on historical observations.

Training uses 96 quarters, 1984Q1-2007Q4, of CPI inflation and the effective
federal funds rate from the retained December 1, 2026 data snapshot. The two
sample means serve as fixed observation offsets. These are current-vintage
retrospective diagnostics, not a real-time forecast competition. The source
calibration itself was informed by older historical observations.

The estimated parameters are logarithms of source-relative shock standard
deviations. If the source loading for innovation j is B_j and its covariance
contribution is P_j, then process and stationary covariances are respectively
sum_j exp(2 theta_j) B_j B_j' and sum_j exp(2 theta_j) P_j. A stationary Gaussian
innovations likelihood therefore permits exact estimation without changing
the private equilibrium or the policy rule. Missing observations use partial
updates while retaining calendar time. There is no added measurement noise.

The common-scale comparator constrains all three theta values to coincide.
Both specifications use the same sample means. Three initial points verify
the selected unrestricted optimum. The fitted relative scales are approximately
0.879 (productivity), 0.635 (spending), and 0.757 (markup), versus a common scale
of 0.702. The unrestricted fit improves log likelihood by only 1.275. Its
conditional likelihood-ratio statistic is 2.550 for two additional parameters;
the conventional chi-square approximation gives p=0.279. This approximation
conditions on the maintained structure and sample-mean treatment; it is not
an unconditional identification claim. The source relative shock mix remains
a reasonable benchmark rather than being decisively displaced by estimation.

## Identification and recovery

Distinct covariance contributions at lags 0, 1, and 4 yield a normalized
moment Jacobian of rank three, with condition number about 4.37. The local
log-scale likelihood Hessian has positive eigenvalues approximately 5.37,
171.09, and 189.05. These establish local information under the maintained
model, not strong finite-sample identification of every disturbance.

Profile likelihood is more informative than curvature alone. Conditional
95% profile ranges for source-relative SD multipliers are approximately
0.546-0.746 for spending and 0.660-0.880 for markup. The productivity lower
profile does not close before the numerical near-zero boundary; its upper
endpoint is about 1.688. Do not present productivity as tightly measured.

Forty independent synthetic samples of the actual training length and five
samples of length 2000 are generated under the fitted model. All three
scales and both sample means are refitted. At training length, the spending
and markup median scale estimates are near their known generating values;
the productivity estimate frequently approaches zero. This reveals the
limited information about slow productivity dynamics after sample means are
estimated. Longer samples improve recovery. The synthetic exercise validates
estimator behavior under known parameters, not the historical truth of the
model's latent disturbances. All draws, not just favorable ones, are retained.

## Held-out evaluation

All post-training forecasts freeze the means and estimated scales. At each
origin from 2007Q4 onward, the preceding 80 calendar quarters infer the state.
The same information dates and target masks compare the fitted shock mix,
the published mix with a common fitted scale, persistence, and the training
mean. Forecast horizons are one and four quarters; the four-quarter series
begins in 2008Q4 so no pre-training-completion forecast uses fitted parameters.
The omitted 2025Q4/2026Q1 inflation observations retain calendar positions.

Pooled 2008-2026 RMSEs, in annualized log percentage points:

| Outcome | Horizon | Estimated mix | Published mix | Persistence | Mean |
|---|---:|---:|---:|---:|---:|
| Inflation | 1 | 2.499 | 2.513 | 2.860 | 2.764 |
| Inflation | 4 | 2.726 | 2.739 | 3.704 | 2.783 |
| Rate | 1 | 0.542 | 0.606 | 0.428 | 4.197 |
| Rate | 4 | 1.997 | 2.253 | 1.318 | 4.242 |

The fitted mix improves rate forecasts relative to the fixed mix but does
not beat persistence on pooled rates. Pooled inflation improvement over the
published mix is small, with block intervals containing zero. Outcomes vary
across episodes; the post-2022 one-year rate forecast becomes worse. Paired
four-quarter circular-block intervals use 1000 resamples and a fixed seed.
These results support a modest calibration refinement, not a claim that the
historical liftoff problem has been solved.

## Connecting uncertainty to the policy experiment

Every scenario retunes current-inflation gains/inertia, rolling-13 gains/
inertia, and fading gains/inertia/decay with mean information age at most 12
quarters. Rolling-13 is a fixed practical window in this sensitivity exercise;
it is not claimed to be the optimal rolling length in every scenario. The
common rate-level SD cap is 3.13269173. Keeping a common bound on memory
avoids allowing an arbitrarily large normalized fading coefficient to define
the policy comparison. The separate memory-design module investigates longer
histories and the unconstrained memory limit.

The 13 declared scenarios distinguish absolute scale from composition:

1. Published calibration.
2. Estimated absolute shock SDs.
3. Estimated composition, with a common rescaling that restores the source
   baseline policy's rate variance.
4. Six profile-endpoint compositions, normalized the same way.
5. Half and double spending innovation variance, both in absolute units and
   after the same composition-only normalization.

The estimated absolute-scale fading gain is about 22.40%, while its
composition-only gain is 17.68%. The source practical fading gain is 16.07%.
The six normalized profile endpoint gains span approximately 16.00%-20.58%.
The result is therefore not confined to one exact published shock mixture.
These points are sensitivity scenarios selected from profile diagnostics,
not an exhaustive confidence region.

Halving/doubling spending variance produces gains of 20.07%/9.60% in absolute
units and 17.96%/11.99% after composition normalization. Thus the amount and
mix of disturbances affect the size of the advantage even when its sign
persists. The source spending SD 0.224 refers to government purchases, not
a 22.4% direct shock to aggregate GDP.

## One fixed policy under uncertain composition

A finite-scenario minimax-regret calculation uses published composition,
estimated composition, and all six normalized profile endpoint compositions.
The oracle loss in each scenario is the best of the separately tuned current,
rolling-13, and bounded-memory fading policies described above. One fixed
fading rule minimizes the worst loss relative to those oracles while obeying
the rate cap in every scenario. Inertia, both gains, and decay are chosen
together using an epigraph formulation and eight starts.

The selected rule has rho=1, k_pi approximately 2.5434, k_x approximately
0.147662, and decay=12/13. Its central-case cost is about 1.66%, and its maximum
relative regret across the eight scenarios is about 12.27%. All scenario caps
hold. The central-case optimized policy by itself breaches two scenario caps.
These are numerical results for a declared finite menu and policy family;
they do not guarantee robustness against every data-consistent parameter
combination or every alternative policy family.

An independent reconstruction builds fresh equilibrium solutions with each
rescaled parameter object. It agrees with all 39 selected-policy rows and
the robust covariance-mixture calculation to about 4e-15 in reported units.

## Reproduction and verification

Run from the project root with numerical-library threading limited to one:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 uv run python -m eolie.shock_mix --root . --with-policy
uv run pytest -q tests/test_eolie_shock_mix.py
```

The policy stage depends on `eolie.memory_design` and can run alone with
`--policy-only` after the empirical JSON exists. Primary outputs are
`results/eolie_shock_mix_empirical.json`, `results/eolie_shock_mix_policy.json`,
the matching prediction/score/recovery CSV files, and
`results/eolie_shock_mix_audit.json`. The complete optimizer histories remain
in `results/eolie_shock_mix_optimizer.json`. Figures show parameter uncertainty,
held-out comparisons, and gains across every scenario.

Tests compare the likelihood and latent states against the existing independent
filter, reconstruct covariances with fresh parameter objects, verify that
future observations cannot alter earlier posterior states, verify the
common-scale state-inference invariance, and check that the unrestricted fit
contains the common-scale comparator.
