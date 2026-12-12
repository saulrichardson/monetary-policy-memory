"""Fair response tuning and fixed-policy robustness under a common rate budget."""

from __future__ import annotations

import json
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .model import Params, Policy, coefficients, moments, solve
from .run import policy_for


def constrained_optimum(
    p: Params, q: Policy, cap: float, bounds=((1.01, 20.0), (0.0, 3.0))
) -> dict:
    """Tune feedback under a common limit on interest-rate level volatility.

    Parameters
    ----------
    p : Params
        Structural calibration held fixed during the search.
    q : Policy
        Rule whose memory and smoothing are fixed; its inflation and
        output-gap feedback coefficients are optimized.
    cap : float
        Upper limit on the annualized interest-rate level standard deviation,
        in percentage points. This is not a limit on individual rate paths
        or on changes in the interest rate.
    bounds : tuple of two (float, float) pairs, optional
        Lower and upper bounds for inflation and output feedback.

    Returns
    -------
    dict
        Best feasible policy and moments, cap, convergence and boundary
        diagnostics, and constraint residual. If the preliminary rate-SD
        search cannot satisfy the cap, returns ``feasible=False`` with the
        smallest SD found and a NaN loss, preserving the failed case.

    Raises
    ------
    ValueError
        If no SLSQP start converges to a feasible rule after the preliminary
        search finds a potentially feasible region.

    Notes
    -----
    Three bounded starts minimize rate SD; five SLSQP starts then minimize
    quadratic stabilization loss. This is a numerical multistart search,
    not a proof of global optimality over the continuous coefficient domain.
    """

    def calc(v):
        return moments(solve(p, replace(q, phi_pi=float(v[0]), phi_x=float(v[1]))))

    minimum_runs = [
        minimize(
            lambda v: calc(v)["rate_sd"],
            v,
            method="L-BFGS-B",
            bounds=bounds,
            options={"ftol": 1e-12, "maxiter": 180},
        )
        for v in [[1.5, 0.5], [3.0, 0.0], [10.0, 1.0]]
    ]
    minimum = min(minimum_runs, key=lambda r: r.fun)
    if minimum.fun > cap + 1e-7:
        return {
            **asdict(q),
            "rate_sd_cap": cap,
            "feasible": False,
            "success": False,
            "minimum_rate_sd": float(minimum.fun),
            "minimum_rate_phi_pi": float(minimum.x[0]),
            "minimum_rate_phi_x": float(minimum.x[1]),
            "loss": float("nan"),
            "reason": "The smallest rate SD found within the coefficient domain exceeds the requested limit.",
        }
    runs = []
    for start in [[1.1, 0.05], [1.5, 0.1], [1.5, 0.5], [3.0, 0.25], [10.0, 1.0]]:
        r = minimize(
            lambda v: calc(v)["loss"],
            start,
            method="SLSQP",
            bounds=bounds,
            constraints=[{"type": "ineq", "fun": lambda v: cap - calc(v)["rate_sd"]}],
            options={"maxiter": 180, "ftol": 1e-9},
        )
        runs.append(r)
    good = [r for r in runs if r.success and calc(r.x)["rate_sd"] <= cap + 1e-7]
    if not good:
        raise ValueError("No converged feasible constrained optimum")
    opt = min(good, key=lambda r: r.fun)
    mm = calc(opt.x)
    return {
        **asdict(replace(q, phi_pi=float(opt.x[0]), phi_x=float(opt.x[1]))),
        **mm,
        "rate_sd_cap": cap,
        "feasible": True,
        "success": bool(opt.success),
        "converged_starts": len(good),
        "multistart_loss_spread": float(max(r.fun for r in good) - min(r.fun for r in good)),
        "coefficient_boundary": bool(
            any(abs(opt.x[j] - b) < 1e-5 for j in range(2) for b in bounds[j])
        ),
        "constraint_residual": mm["rate_sd"] - cap,
    }


def run(root: Path) -> dict:
    """Run constrained tuning and the coarse fixed-policy robustness audit.

    Parameters
    ----------
    root : pathlib.Path
        Output root with an existing ``results`` directory. Files prefixed
        ``eolie_activity`` are written or overwritten there.

    Returns
    -------
    dict
        Common rate-SD cap, primary constrained policies, expanded-domain
        audit, and coarse finite-menu robustness selections.

    Notes
    -----
    The 288-policy menu evaluates five price-stickiness scenarios. A fixed
    robust rule must satisfy the cap in every scenario; its comparator may
    choose a different feasible rule in each scenario. The finer menu in
    ``eolie.refinement`` supplies the final reported robustness result.
    """
    p = Params()
    cap = moments(solve())["rate_sd"]
    rows = []
    audits = []
    for multiple in [0.75, 1.0, 1.25, 1.5]:
        for kind, n in [("current", 1), ("rolling", 12), ("geometric", 12)]:
            r = constrained_optimum(p, policy_for(kind, n), cap * multiple)
            r["budget_multiple"] = multiple
            rows.append(r)
            if multiple == 1:
                wide = constrained_optimum(
                    p, policy_for(kind, n), cap, bounds=((1.01, 40.0), (0.0, 6.0))
                )
                audits.append(
                    {
                        "kind": kind,
                        "primary_loss": r["loss"],
                        "expanded_loss": wide["loss"],
                        "absolute_loss_difference": abs(r["loss"] - wide["loss"]),
                        "expanded_boundary": wide["coefficient_boundary"],
                    }
                )
    pd.DataFrame(rows).to_csv(root / "results/eolie_activity_frontier.csv", index=False)
    pd.DataFrame(audits).to_csv(root / "results/eolie_activity_audit.csv", index=False)
    baseline = [r for r in rows if r["budget_multiple"] == 1.0]
    menu = [
        policy_for(k, n, phi_pi=pi, phi_x=x)
        for k, n in [("current", 1), ("rolling", 12), ("geometric", 12)]
        for pi in [1.1, 1.5, 2.0, 2.5, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0]
        for x in [0.0, 0.125, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
    ]
    alphas = [0.7, 0.75, 0.8, 0.85, 0.9]
    L = np.full((len(menu), len(alphas)), np.inf)
    R = L.copy()
    allrows = []
    for i, q in enumerate(menu):
        for j, a in enumerate(alphas):
            pp = replace(p, calvo=a)
            try:
                s = solve(pp, q)
                m = moments(s)
                L[i, j] = m["loss"]
                R[i, j] = m["rate_sd"]
                allrows.append(
                    {
                        "policy_id": i,
                        "calvo": a,
                        "kappa": coefficients(pp)["kappa"],
                        **asdict(q),
                        **m,
                        "valid": True,
                        "rate_budget_feasible": m["rate_sd"] <= cap + 1e-8,
                    }
                )
            except (ValueError, np.linalg.LinAlgError) as error:
                allrows.append(
                    {
                        "policy_id": i,
                        "calvo": a,
                        **asdict(q),
                        "valid": False,
                        "rate_budget_feasible": False,
                        "error": str(error),
                    }
                )
    feasible = R <= cap + 1e-8
    all_feasible = feasible.all(axis=1)
    oracle = np.min(np.where(feasible, L, np.inf), axis=0)
    regret = L / oracle - 1
    central = int(np.argmin(np.where(feasible[:, 2], L[:, 2], np.inf)))
    robust = int(np.argmin(np.where(all_feasible, np.max(regret, axis=1), np.inf)))
    is_current = np.array([q.kind == "current" for q in menu])
    current = int(np.argmin(np.where(all_feasible & is_current, np.max(regret, axis=1), np.inf)))
    chosen = []
    pathrows = []
    for label, idx in [
        ("central_calibration", central),
        ("minimax_regret", robust),
        ("current_only_minimax", current),
    ]:
        chosen.append(
            {
                "selection": label,
                "policy_id": idx,
                **asdict(menu[idx]),
                "central_loss": float(L[idx, 2]),
                "max_rate_sd": float(max(R[idx])),
                "budget_violations": int(sum(~feasible[idx])),
                "worst_feasible_comparator_excess_percent": float(max(regret[idx]) * 100),
                "mean_feasible_comparator_excess_percent": float(np.mean(regret[idx]) * 100),
                "central_cost_vs_central_choice_percent": float(
                    100 * (L[idx, 2] / L[central, 2] - 1)
                ),
            }
        )
        for j, a in enumerate(alphas):
            pathrows.append(
                {
                    "selection": label,
                    "calvo": a,
                    "loss": float(L[idx, j]),
                    "rate_sd": float(R[idx, j]),
                    "rate_sd_cap": cap,
                    "feasible": bool(feasible[idx, j]),
                    "oracle_loss": float(oracle[j]),
                    "excess_loss_percent": float(100 * regret[idx, j]),
                    "interpretation": "Excess loss is regret only for a feasible rule; negative values can arise for an infeasible central choice.",
                }
            )
    pd.DataFrame(allrows).to_csv(root / "results/eolie_activity_menu.csv", index=False)
    pd.DataFrame(chosen).to_csv(root / "results/eolie_activity_choices.csv", index=False)
    pd.DataFrame(pathrows).to_csv(root / "results/eolie_activity_choice_paths.csv", index=False)
    out = {
        "rate_sd_cap": cap,
        "cap_units": "Annualized log percentage points; stationary rate-level standard deviation, not a pathwise bound.",
        "primary_comparison": baseline,
        "expanded_domain_audit": audits,
        "menu_count": len(menu),
        "feasible_in_all_scenarios": int(sum(all_feasible)),
        "scenarios": alphas,
        "selected": chosen,
        "scenario_interpretation": "Calvo sensitivity set chosen by design; not an estimated confidence set.",
        "oracle": "Best feasible candidate in the same 288-policy menu for each known scenario.",
        "cost_of_robustness_percent": float(100 * (L[robust, 2] / L[central, 2] - 1)),
        "limits": "The common rate-volatility budget is a design constraint. It does not impose a lower bound or cap individual rate realizations. All policies have rho=.8; memory choices are current, rolling12, or same-mean-age geometric.",
    }
    (root / "results/eolie_activity_summary.json").write_text(json.dumps(out, indent=2) + "\n")
    return out
