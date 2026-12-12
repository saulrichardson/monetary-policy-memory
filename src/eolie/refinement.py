"""Numerical resolution audit for the finite policy-menu robustness result."""

import json
import time
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

from .model import Params, moments, solve
from .run import policy_for


def run(root: Path) -> dict:
    """Evaluate the finer finite policy menu for fixed-policy minimax regret.

    Parameters
    ----------
    root : pathlib.Path
        Output root with an existing ``results`` directory. Refinement JSON,
        selected-policy CSV, and scenario-path CSV files are overwritten.

    Returns
    -------
    dict
        Scenario set, rate-SD cap, menu and feasibility counts, selected
        policies, scenario-specific oracle losses, and elapsed time.

    Notes
    -----
    The deterministic 10,962-policy menu contains every coarse-menu policy
    and uses the same coefficient domain. Five Calvo scenarios change both
    the Phillips slope and markup-shock loading. Robust selection is exact
    within this finite menu, not a continuous-domain optimum. Every selected
    robust rule must satisfy the common rate-level SD cap in all scenarios.
    """
    start = time.perf_counter()
    p = Params()
    cap = moments(solve())["rate_sd"]
    alphas = [0.7, 0.75, 0.8, 0.85, 0.9]
    pis = sorted(
        set([1.1, 1.5, 2.0, 2.5, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0])
        | set(np.linspace(1.1, 20.0, 77))
    )
    xs = sorted(set([0.0, 0.125, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]) | set(np.linspace(0.0, 2.0, 41)))
    menu = [
        policy_for(kind, n, phi_pi=float(pi), phi_x=float(x))
        for kind, n in [("current", 1), ("rolling", 12), ("geometric", 12)]
        for pi in pis
        for x in xs
    ]
    L = np.full((len(menu), len(alphas)), np.inf)
    R = L.copy()
    invalid = 0
    for j, a in enumerate(alphas):
        pp = replace(p, calvo=a)
        for i, q in enumerate(menu):
            try:
                m = moments(solve(pp, q))
                L[i, j] = m["loss"]
                R[i, j] = m["rate_sd"]
            except (ValueError, np.linalg.LinAlgError):
                invalid += 1
    feasible = R <= cap + 1e-8
    allgood = feasible.all(axis=1)
    oracle = np.min(np.where(feasible, L, np.inf), axis=0)
    regret = L / oracle - 1
    central = int(np.argmin(np.where(feasible[:, 2], L[:, 2], np.inf)))
    robust = int(np.argmin(np.where(allgood, regret.max(axis=1), np.inf)))
    current_mask = np.array([q.kind == "current" for q in menu])
    current = int(np.argmin(np.where(allgood & current_mask, regret.max(axis=1), np.inf)))
    selected = []
    paths = []
    for name, i in [
        ("central_calibration", central),
        ("minimax_regret", robust),
        ("current_only_minimax", current),
    ]:
        selected.append(
            {
                "selection": name,
                **asdict(menu[i]),
                "central_loss": float(L[i, 2]),
                "max_rate_sd": float(R[i].max()),
                "budget_violations": int(sum(~feasible[i])),
                "worst_excess_loss_percent": float(100 * regret[i].max()),
                "central_cost_percent": float(100 * (L[i, 2] / L[central, 2] - 1)),
                "scenario_losses": L[i].tolist(),
                "scenario_rate_sds": R[i].tolist(),
            }
        )
        for j, a in enumerate(alphas):
            paths.append(
                {
                    "selection": name,
                    "calvo": a,
                    "loss": float(L[i, j]),
                    "rate_sd": float(R[i, j]),
                    "rate_sd_cap": cap,
                    "feasible": bool(feasible[i, j]),
                    "oracle_loss": float(oracle[j]),
                    "excess_loss_percent": float(100 * regret[i, j]),
                }
            )
    pd.DataFrame(selected).drop(columns=["scenario_losses", "scenario_rate_sds"]).to_csv(
        root / "results/eolie_refined_choices.csv", index=False
    )
    pd.DataFrame(paths).to_csv(root / "results/eolie_refined_choice_paths.csv", index=False)
    out = {
        "meaning": "Finer menu over the same domain, containing all coarse candidates. The original 288-policy experiment remains separate.",
        "rate_sd_cap": cap,
        "scenarios": alphas,
        "menu_count": len(menu),
        "invalid_cases": invalid,
        "all_scenario_feasible_count": int(sum(allgood)),
        "selected": selected,
        "oracle_losses": oracle.tolist(),
        "seconds": time.perf_counter() - start,
    }
    (root / "results/eolie_refinement.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2), flush=True)
    return out


if __name__ == "__main__":
    run(Path.cwd())
