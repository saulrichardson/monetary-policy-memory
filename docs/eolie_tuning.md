# Fully tuned policy-memory comparison

The stronger question is whether averaging inflation still helps after the current-inflation benchmark can choose its own interest-rate persistence. The answer in this calibrated linear model is yes, but the gain is substantially smaller than in the fixed-persistence experiment. The improvement at the exact increment-rule limit is **13.74% for a twelve-quarter rolling average and 14.07% for the matched-age fading average**, relative to the separately retuned current-inflation rule. Their small difference does not establish a universally superior averaging shape.

The extension is implemented in `src/eolie/tuning.py`. The baseline equilibrium implementation and previously published source-reconstruction outputs are unchanged. The core model SHA256 remains `b26a85df8166a2c50b3e8b6d79f88150291b0d84528b14a02b3dcf441b93aaf6`.

## Policy parameterization and common constraints

Write the rule directly in terms of its immediate effects:

\[
i_t=\rho i_{t-1}+k_\pi A_t+k_x x_t,
\qquad
k_\pi=(1-\rho)\phi_\pi,\quad
k_x=(1-\rho)\phi_x.
\]

The inflation signal is current inflation, a normalized twelve-quarter rolling average, or a normalized geometric average with decay \(11/13\). The two averaging signals have mean observation age 5.5 quarters. Every comparison imposes the same rate-**level** standard-deviation limit, **3.13269172885 annualized percentage points**. This is the source-calibration current-rule value, held fixed across families and structural scenarios.

The main shared impact domain is \(0.001\leq k_\pi\leq4\), \(0\leq k_x\leq0.6\). Its upper limits equal the previous maximum impacts at \(\rho=0.8\), but the search does not impose an artificial ceiling on \(\phi_\pi\) as persistence rises. All three main selected impact pairs are interior. Expanding the domain to \([0.0001,8]\times[0,1.2]\) changes their losses by less than \(1.1\times10^{-10}\).

The objective is

\[
J=\operatorname{Var}(400\pi_t)
+\lambda_x\operatorname{Var}(100x_t)
+0.02\operatorname{Var}(400i_t).
\]

The primary comparison uses \(\lambda_x=1\). These are stabilization losses under a stated objective, not consumption-equivalent welfare estimates. The volatility budget does not impose a floor on realized interest rates.

## What changes when persistence is treated fairly

| Comparison | Current rule loss | Rolling loss | Fading loss | Rolling improvement | Fading improvement |
|---|---:|---:|---:|---:|---:|
| Fixed \(\rho=0.8\) for all | 14.81478 | 10.32488 | 10.53289 | 30.31% | 28.90% |
| Same total inflation-filter mean age | 12.34069 | 10.32488 | 10.53289 | 16.33% | 14.65% |
| Joint tuning with \(\rho\leq0.995\) | 11.27686 | 9.70317 | 9.67068 | 13.96% | 14.24% |
| Exact increment-rule closure | 11.23550 | 9.69223 | 9.65511 | 13.74% | 14.07% |

For the matched-age diagnostic, the current rule uses \(\rho=19/21\), giving rate-filter mean age 9.5 quarters. The two averages retain \(\rho=0.8\), so their mean age is \(5.5+0.8/(1-0.8)=9.5\). Each rule retunes both impact gains. Matching this one moment does not equate the entire inflation filter or the output-feedback filter.

Joint optimization profiles the upper persistence limits 0.8, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999, and 0.9999. Every family selects the upper limit throughout. The result is therefore a boundary limit, not an interior estimate of an optimal persistence coefficient. Seeded constrained differential evolution independently reproduces the three main multistart solutions to approximately \(10^{-8}\) in loss before local polishing.

At \(\rho=1\), the rule becomes

\[
\Delta i_t=k_\pi A_t+k_xx_t.
\]

This tells the central bank how much to change the rate each quarter. No finite \(\phi_\pi\) represents positive \(k_\pi\) at this endpoint. The independent descriptor implementation in `eolie.mechanism` sets the policy row directly, rather than dividing by zero or treating an enormous normalized coefficient as the endpoint. The solved equilibrium remains stationary: the feedback system, rather than the lagged-rate coefficient alone, determines stability.

The independently retuned endpoint impacts are:

| Inflation signal | \(k_\pi\) | \(k_x\) | Inflation SD | Output-gap SD | Rate SD |
|---|---:|---:|---:|---:|---:|
| Current | 0.57167 | 0.10659 | 2.23113 | 2.46196 | 3.13269 |
| Rolling 12 | 1.73398 | 0.15565 | 2.06780 | 2.28476 | 3.13269 |
| Fading, decay 11/13 | 1.52300 | 0.15429 | 2.04407 | 2.29796 | 3.13269 |

The endpoint source is `results/eolie_mechanism_closure.json`; it contains every unrounded moment and the independent multistart and expanded-domain checks. `eolie_tuned_selected.json` retains the \(\rho\leq0.995\) comparison separately, so the endpoint is never silently substituted for that constrained experiment.

## The objective changes the shape ranking

The weight frontier retunes every rule at \(\lambda_x\in\{0.048,0.25,1,2,4\}\), with \(\rho\leq0.995\) and the common rate-SD cap. All families use the same expanded impact domain \([0.0001,8]\times[0,1.2]\). This expansion matters at the lowest output weight: the rolling rule wants \(k_\pi=4.14186\), slightly beyond the main domain. The current rule's zero output response there is a lower-bound choice, not an upper-domain truncation.

| Output-gap variance weight | Current loss | Rolling loss | Fading loss |
|---|---:|---:|---:|
| 0.048 | 2.91556 | 2.49546 | 2.38593 |
| 0.25 | 5.30883 | 4.70303 | 4.61075 |
| 1 | 11.27686 | 9.70317 | 9.67068 |
| 2 | 16.21922 | 14.19428 | 14.19948 |
| 4 | 23.25257 | 21.23645 | 21.25970 |

Both averaging families outperform the retuned current rule across these five stated objectives. Fading performs better when inflation stabilization receives relatively more weight; rolling becomes slightly better at weights 2 and 4. The main result concerns the value of additional inflation memory, while a precise shape preference is conditional on the objective and structural calibration.

## A fixed policy under structural uncertainty

The uncertainty exercise varies the Calvo probability over \(\{0.7,0.75,0.8,0.85,0.9\}\). Changing this parameter changes both the Phillips slope and the markup-shock loading. This is a declared design-sensitivity set, not an estimated confidence region. A single implementable rule must satisfy the common rate-SD cap in all five economies.

For a candidate \(q\), the criterion is

\[
\min_q\max_{a\in\mathcal A}\left[\frac{J(q;a)}{J^*(a)}-1\right],
\qquad
\operatorname{SD}(400i_t;q,a)\leq\bar\sigma_i
\quad\text{for every }a\in\mathcal A.
\]

The scenario-specific comparator \(J^*(a)\) can choose a different feasible policy with knowledge of each economy. It is an informational benchmark, not a fixed policy available to the uncertain decision-maker.

The search first evaluates 2,914 coarse candidates, then 56,314 candidates containing every coarse rule. The menus vary \(\rho\in\{0,0.4,0.8,0.9,0.95,0.98,0.995,1\}\) and both impact gains, retaining the separately tuned nominal and endpoint rules. Across the finer grid, 30,469 failed or inadmissible policy-scenario solves remain explicitly infinite in the saved arrays and are excluded from admissible choices.

Fifteen constrained scenario/family optimizations then refine the oracle estimates. A four-variable epigraph optimization—\(\rho,k_\pi,k_x,t\)—minimizes the largest relative loss subject to all five rate caps and all five regret bounds. The fifteen oracle and three robust candidates are appended to the same finite menu. Final selection is exact over this **56,332-candidate enlarged menu**; continuous multistart searches are numerical evidence rather than a global continuous-domain certificate.

The final robust choice is a fading-average increment rule:

\[
\Delta i_t=1.23230 A_t+0.15011x_t.
\]

Holding the other term fixed, one percentage point of annualized average inflation calls for a 1.23230-percentage-point increase in the annualized policy rate. A one-percent positive output gap calls for about a 0.60045-percentage-point increase. These are rule mechanics, not an exogenous forecast of what happens when measured inflation rises.

| Design | Central loss | Cost at central calibration | Largest rate SD across scenarios | Cap violations |
|---|---:|---:|---:|---:|
| Nominal fading increment rule | 9.65511 | — | 3.29366 | 2 |
| Fixed robust fading increment rule | 9.85369 | 2.05675% | 3.13269 | 0 |

The robust rule has **11.93673% worst-case regret**. Its relative losses at the five Calvo values are **11.93673%, 5.73382%, 2.05675%, 4.18210%, and 11.93673%**. It balances the two extreme economies, while the rate budget binds in the fastest-price-adjustment scenario, \(\alpha=0.7\). The nominal policy violates the rate budget at \(\alpha=0.7\) and 0.75. Its infeasible comparisons are not presented as valid regret.

Resolution matters: the coarse menu selected a rolling rule, the finer menu selected a fading rule with 2.34407% central cost and 12.88106% worst regret, and constrained candidate polishing reduced those to 2.05675% and 11.93673%. The refined result replaces the old fixed-\(\rho=0.8\) robustness headline; that earlier 3.859% experiment remains a separate conditional comparison.

## Numerical and independent checks

- All 60 scenario-oracle starts and all 40 robust-epigraph starts converged to feasible solutions. The largest oracle multistart loss spread is \(1.21\times10^{-10}\); within-family robust regret spreads are below \(10^{-12}\).
- No robust candidate improves any of the already polished oracle losses. The five final oracle losses are 13.58648, 11.61791, 9.65511, 7.46866, and 5.34217.
- Independent review reconstructs the exact finite selection from the saved arrays: 20,133 candidates are feasible in all scenarios, and the selected nominal and robust IDs are 56,322 and 56,331. Direct descriptor reevaluation of 85 policy-scenario entries, including selected and seeded random cases, reproduces valid entries exactly and confirms rejected entries. See `eolie_mechanism_robust_review.json`.
- The new nine-test suite checks the impact/source-rule equivalence, matched-age interpretation, reproduction of all three fixed-persistence optima, persistence-bound reporting, explicit rejection of endpoint division, and robust feasibility semantics. An infeasible apparent winner cannot enter the robust choice.

These checks establish faithful computation and internal comparison. Empirical model validation, effective-lower-bound episodes, and historical interpretation are separate analyses and are not replaced by optimizer convergence.

## Reproduction, files, and storage

Run the stages in this order after the baseline source reconstruction:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m eolie.tuning --root .
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m eolie.mechanism --root .
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m eolie.tuning --root . --robust-only
```

The last command requires both `eolie_tuned_selected.json` and `eolie_mechanism_closure.json`; missing inputs raise an error with the required ordering. Their hashes are recorded. It rebuilds the grids, polishes the candidates, and renders the robust figure. `--quick` is an exploratory option that skips global/domain/weight audits; it is not the final reproduction command.

Main results are `eolie_tuned_selected.csv`, `eolie_tuned_rho_profiles.csv`, `eolie_tuned_expanded_domain.csv`, and `eolie_tuned_objective_frontier.csv`. The final uncertainty result is in `eolie_tuned_robust_polished.json`, `eolie_tuned_robust_polished_selected.csv`, and `eolie_tuned_robust_polished_paths.csv`. The coarse/finer results are retained separately for resolution auditing.

The new figures are `eolie_tuned_comparison`, `eolie_tuned_frontier`, and `eolie_tuned_robustness`, each exported as PDF and PNG. Selected tables remain CSV/JSON for inspection. Complete robust-menu losses, rates, policy coordinates, and validity markers use compressed NumPy NPZ arrays, totaling about 7.65 MB for the two audited stages. That format preserves the full numeric evidence without a much larger repeated-label CSV and introduces no new dependency.

Observed wall times were about 47 seconds for the main tuning stages, 53 seconds for the finer robustness enumeration, and 2.3 seconds for oracle/epigraph refinement, with one BLAS thread. This larger search remains practical serially; the main extension uses the same deterministic ordering and keeps failed numerical cases visible.
