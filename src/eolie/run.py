"""Reproduce the source benchmark and run controlled policy comparisons."""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .model import (
    Params,
    Policy,
    coefficients,
    covariance_by_shock,
    impulse_responses,
    moments,
    solve,
)

SOURCE_SDS = np.array(
    [[3.24, 2.37, 3.15], [3.02, 2.43, 2.37], [3.77, 2.03, 7.11], [3.14, 2.21, 4.72]]
)
SOURCE_LOSSES = np.array(
    [
        [16.11, 16.30, 16.50, 10.77, 11.53, 12.29],
        [15.06, 15.17, 15.29, 9.43, 9.86, 10.29],
        [18.35, 19.37, 20.38, 14.42, 18.31, 22.20],
        [14.74, 15.18, 15.63, 10.07, 11.79, 13.50],
    ]
)
WEIGHTS = [(1.0, 0.0), (1.0, 0.02), (1.0, 0.04), (0.048, 0.0), (0.048, 0.077), (0.048, 0.154)]


def policy_for(
    kind: str, n: int, rho: float = 0.8, phi_pi: float = 1.5, phi_x: float = 0.5
) -> Policy:
    """Construct a rule with matched mean observation age across memory types.

    Parameters
    ----------
    kind : {'current', 'rolling', 'geometric'}
        Inflation signal used in the interest-rate rule.
    n : int
        Positive rolling window used to define memory length. Geometric
        decay is ``(n - 1) / (n + 1)``, matching the rolling mean age.
    rho : float, optional
        Interest-rate smoothing coefficient.
    phi_pi, phi_x : float, optional
        Responses to the inflation signal and current output gap.

    Returns
    -------
    Policy
        Rule with normalized averaging weights and the requested feedback.
    """
    return Policy(
        kind=kind,
        window=n,
        rho=rho,
        phi_pi=phi_pi,
        phi_x=phi_x,
        decay=(n - 1) / (n + 1) if kind == "geometric" else 0.0,
    )


def optimize_policy(p: Params, policy: Policy, bounds=((1.01, 20.0), (0.0, 3.0))) -> dict:
    """Tune feedback coefficients by deterministic multistart optimization.

    Parameters
    ----------
    p : Params
        Structural calibration held fixed during the search.
    policy : Policy
        Rule whose memory and smoothing are fixed. Only ``phi_pi`` and
        ``phi_x`` are optimized.
    bounds : tuple of two (float, float) pairs, optional
        Lower and upper bounds for the inflation and output coefficients.

    Returns
    -------
    dict
        Selected policy, stationary moments, optimizer status, coefficient
        boundary flag, multistart loss spread, and equilibrium diagnostics.

    Notes
    -----
    Four L-BFGS-B starts minimize the quadratic loss without a rate-volatility
    constraint. This is a domain audit, not the primary fair comparison.
    Multistart convergence does not certify a global continuous optimum.
    """

    def objective(v):
        try:
            return moments(solve(p, replace(policy, phi_pi=float(v[0]), phi_x=float(v[1]))))["loss"]
        except (ValueError, np.linalg.LinAlgError):
            return 1e9

    starts = [[1.5, 0.5], [4.0, 0.1], [10.0, 1.0], [min(18.0, bounds[0][1]), 0.0]]
    opts = [
        minimize(
            objective,
            np.array(s),
            method="L-BFGS-B",
            bounds=bounds,
            options={"ftol": 1e-12, "gtol": 1e-7, "maxiter": 160},
        )
        for s in starts
    ]
    opt = min(opts, key=lambda r: r.fun)
    q = replace(policy, phi_pi=float(opt.x[0]), phi_x=float(opt.x[1]))
    s = solve(p, q)
    return {
        **asdict(q),
        **moments(s),
        "success": bool(opt.success),
        "boundary": bool(any(abs(opt.x[j] - b) < 1e-5 for j in range(2) for b in bounds[j])),
        "multistart_loss_spread": float(max(o.fun for o in opts) - min(o.fun for o in opts)),
        "equilibrium_residual": s.residual,
        "spectral_radius": s.spectral_radius,
    }


def verification(root: Path) -> dict:
    """Run equilibrium identities and independent covariance calculations.

    Parameters
    ----------
    root : pathlib.Path
        Existing output root containing a ``results`` directory. The check
        report is written to ``results/eolie_checks.json``.

    Returns
    -------
    dict
        Overall pass flag, individual errors and tolerances, and the scope
        of the verification claim.

    Raises
    ------
    AssertionError
        If any of the thirteen checks exceeds its stated tolerance.

    Notes
    -----
    Checks cover equilibrium residuals, impulse-sum covariance, independent
    shock decomposition, zero-memory equivalence, the special-case filter
    interchange identity, and normalized memory age. These are numerical
    checks rather than independent empirical validation.
    """
    p = Params()
    rows = []

    def record(name, error, tolerance):
        error = float(error)
        passed = bool(np.isfinite(error) and error < tolerance)
        rows.append({"name": name, "error": error, "tolerance": tolerance, "passed": passed})
        if not passed:
            raise AssertionError(rows[-1])

    for kind, n in [("current", 1), ("rolling", 12), ("geometric", 12)]:
        s = solve(p, policy_for(kind, n))
        ir = impulse_responses(s, 800)
        ir_cov = np.einsum("tij,tkj->ik", ir, ir)
        record(kind + ": QZ equilibrium residual", s.residual, 1e-10)
        record(
            kind + ": Lyapunov vs independent impulse sum",
            np.max(abs(ir_cov - s.H @ s.cov @ s.H.T)),
            1e-10,
        )
        record(
            kind + ": independent-shock covariance sum",
            np.max(abs(covariance_by_shock(s).sum(axis=0) - ir_cov)),
            1e-10,
        )
    a = solve(p, Policy())
    b = solve(p, Policy(kind="rolling", window=1))
    c = solve(p, Policy(kind="geometric", decay=0.0))
    record(
        "Zero added memory reproduces current-rule covariance",
        max(
            abs(a.H @ a.cov @ a.H.T - b.H @ b.cov @ b.H.T).max(),
            abs(a.H @ a.cov @ a.H.T - c.H @ c.cov @ c.H.T).max(),
        ),
        1e-12,
    )
    swap_a = solve(p, Policy(rho=0.8, phi_x=0.0, kind="geometric", decay=0.6))
    swap_b = solve(p, Policy(rho=0.6, phi_x=0.0, kind="geometric", decay=0.8))
    record(
        "Exact memory-filter interchange with zero output feedback",
        np.max(abs(impulse_responses(swap_a) - impulse_responses(swap_b))),
        1e-11,
    )
    d = 11 / 13
    j = np.arange(1000)
    g = (1 - d) * d**j
    record("Geometric averaging unit total gain", abs(g.sum() - 1), 1e-12)
    record("Matched mean lag, 12-quarter rolling vs geometric", abs(g @ j - 5.5), 1e-12)
    output = {
        "passed": all(r["passed"] for r in rows),
        "checks": rows,
        "meaning": "Implementation verification; not independent empirical validation.",
    }
    (root / "results/eolie_checks.json").write_text(json.dumps(output, indent=2) + "\n")
    return output


def run(root: Path) -> dict:
    """Execute the reproducible numerical investigation and save its artifacts.

    Parameters
    ----------
    root : pathlib.Path
        Existing project or temporary output root. ``results`` and
        ``figures`` subdirectories are created as needed. Existing Eo--Lie
        result and figure files in those directories are overwritten.

    Returns
    -------
    dict
        Source reconstruction, numerical checks, memory comparisons,
        coefficient-domain audits, constrained tuning, finite-menu
        robustness, and elapsed time. The same summary is saved as JSON.

    Notes
    -----
    All experiments use the explicit source calibration; no external data
    are fetched. Tables use CSV, structured metadata use JSON, and figures
    are saved as both PNG and PDF. Empirical validation is a separate entry
    point and is not run here.
    """
    start = time.perf_counter()
    root = Path(root)
    (root / "results").mkdir(exist_ok=True)
    (root / "figures").mkdir(exist_ok=True)
    p = Params()
    src: list[dict[str, Any]] = []
    sloss = []
    policies = [
        policy_for(k, n, rho) for rho in [0.8, 0.0] for k, n in [("current", 1), ("rolling", 12)]
    ]
    for j, q in enumerate(policies):
        s = solve(p, q)
        m = moments(s)
        for k, v in enumerate(["inflation_sd", "output_gap_sd", "rate_sd"]):
            src.append(
                {
                    **asdict(q),
                    "quantity": v,
                    "published": float(SOURCE_SDS[j, k]),
                    "reproduced": m[v],
                    "difference": m[v] - SOURCE_SDS[j, k],
                }
            )
        for k, (wx, wr) in enumerate(WEIGHTS):
            sloss.append(
                {
                    **asdict(q),
                    "output_weight": wx,
                    "rate_weight": wr,
                    "published": float(SOURCE_LOSSES[j, k]),
                    "reproduced": moments(s, wx, wr)["loss"],
                }
            )
    pd.DataFrame(src).to_csv(root / "results/eolie_replication.csv", index=False)
    pd.DataFrame(sloss).to_csv(root / "results/eolie_replication_losses.csv", index=False)
    checks = verification(root)
    print("Source four-case first-order replication and checks complete.", flush=True)
    matched = []
    irfs = []
    decomp = []
    for kind, n in [("current", 1), ("rolling", 12), ("geometric", 12)]:
        q = policy_for(kind, n)
        s = solve(p, q)
        matched.append({**asdict(q), **moments(s)})
        ir = impulse_responses(s, 40) * np.array([400, 100, 400])[None, :, None]
        for t in range(40):
            for v, name in enumerate(["inflation", "output_gap", "interest_rate"]):
                for sh, shock in enumerate(["productivity", "spending", "markup"]):
                    irfs.append(
                        {
                            "kind": kind,
                            "quarter": t,
                            "variable": name,
                            "shock": shock,
                            "response": float(ir[t, v, sh]),
                        }
                    )
        for sh, V in enumerate(covariance_by_shock(s)):
            vv = np.diag(V) * np.array([400, 100, 400]) ** 2
            decomp.append(
                {
                    "kind": kind,
                    "shock": ["productivity", "spending", "markup"][sh],
                    "inflation_variance": vv[0],
                    "output_gap_variance": vv[1],
                    "rate_variance": vv[2],
                    "loss": float(vv @ [1, 1, 0.02]),
                }
            )
    pd.DataFrame(matched).to_csv(root / "results/eolie_matched_shapes.csv", index=False)
    pd.DataFrame(irfs).to_csv(root / "results/eolie_impulses.csv", index=False)
    pd.DataFrame(decomp).to_csv(root / "results/eolie_shock_decomposition.csv", index=False)
    grid = []
    for rho in [0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95]:
        for kind, n in [("current", 1)] + [
            (k, n) for k in ["rolling", "geometric"] for n in [2, 4, 8, 12, 20]
        ]:
            q = policy_for(kind, n, rho)
            try:
                grid.append({**asdict(q), **moments(solve(p, q)), "valid": True})
            except (ValueError, np.linalg.LinAlgError) as error:
                grid.append({**asdict(q), "valid": False, "error": str(error)})
    pd.DataFrame(grid).to_csv(root / "results/eolie_memory_grid.csv", index=False)
    optimized = []
    for rho in [0.0, 0.4, 0.8, 0.9]:
        for kind, n in [("current", 1)] + [
            (k, n) for k in ["rolling", "geometric"] for n in [2, 4, 8, 12, 20]
        ]:
            r = optimize_policy(p, policy_for(kind, n, rho))
            optimized.append(r)
        print("Optimized common response domain at rate smoothing", rho, flush=True)
    op = pd.DataFrame(optimized)
    op.to_csv(root / "results/eolie_optimized.csv", index=False)
    audits = []
    for rho in [0.0, 0.8]:
        for kind in ["current", "rolling", "geometric"]:
            r = op[(op.rho == rho) & (op.kind == kind)].sort_values("loss").iloc[0]
            q = policy_for(kind, int(r.window), rho)
            expanded = optimize_policy(p, q, bounds=((1.01, 40.0), (0.0, 6.0)))
            audits.append(
                {
                    "rho": rho,
                    "kind": kind,
                    "window": int(r.window),
                    "primary_loss": float(r.loss),
                    "expanded_loss": expanded["loss"],
                    "expanded_phi_pi": expanded["phi_pi"],
                    "expanded_phi_x": expanded["phi_x"],
                    "expanded_boundary": expanded["boundary"],
                }
            )
    pd.DataFrame(audits).to_csv(root / "results/eolie_optimization_audit.csv", index=False)
    print("Building finite-menu fixed-policy robustness experiment.", flush=True)
    menu = [
        policy_for(k, n, phi_pi=pi, phi_x=x)
        for k, n in [("current", 1)]
        + [(k, n) for k in ["rolling", "geometric"] for n in [2, 4, 8, 12, 20]]
        for pi in [1.1, 1.5, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0]
        for x in [0.0, 0.125, 0.5, 1.0, 2.0]
    ]
    alphas = [0.7, 0.75, 0.8, 0.85, 0.9]
    rows = []
    losses = np.full((len(menu), len(alphas)), np.inf)
    for j, alpha in enumerate(alphas):
        pp = replace(p, calvo=alpha)
        for i, q in enumerate(menu):
            try:
                s = solve(pp, q)
                mm = moments(s)
                losses[i, j] = mm["loss"]
                rows.append(
                    {
                        "policy_id": i,
                        "calvo": alpha,
                        "kappa": coefficients(pp)["kappa"],
                        **asdict(q),
                        **mm,
                        "valid": True,
                    }
                )
            except (ValueError, np.linalg.LinAlgError) as error:
                rows.append(
                    {
                        "policy_id": i,
                        "calvo": alpha,
                        **asdict(q),
                        "valid": False,
                        "error": str(error),
                    }
                )
    pd.DataFrame(rows).to_csv(root / "results/eolie_robustness_menu.csv", index=False)
    oracle = np.min(losses, axis=0)
    regret = losses / oracle[None, :] - 1
    central = int(np.argmin(losses[:, 2]))
    robust = int(np.argmin(np.max(regret, axis=1)))
    current_indices = np.array([j for j, q in enumerate(menu) if q.kind == "current"])
    robust_current = int(current_indices[np.argmin(np.max(regret[current_indices], axis=1))])
    selected = []
    for name, idx in [
        ("central_calibration", central),
        ("minimax_regret", robust),
        ("current_only_minimax", robust_current),
    ]:
        selected.append(
            {
                "selection": name,
                "policy_id": idx,
                **asdict(menu[idx]),
                "loss_at_central": float(losses[idx, 2]),
                "worst_relative_regret_percent": float(100 * np.max(regret[idx])),
                "mean_relative_regret_percent": float(100 * np.mean(regret[idx])),
                "worst_calvo": alphas[int(np.argmax(regret[idx]))],
            }
        )
    pd.DataFrame(selected).to_csv(root / "results/eolie_selected_policies.csv", index=False)
    oracle_rows = [
        {
            "calvo": a,
            "loss": float(oracle[j]),
            "policy_id": int(np.argmin(losses[:, j])),
            **asdict(menu[int(np.argmin(losses[:, j]))]),
        }
        for j, a in enumerate(alphas)
    ]
    pd.DataFrame(oracle_rows).to_csv(root / "results/eolie_oracle.csv", index=False)
    robustness = {
        "scenarios": alphas,
        "scenario_interpretation": "Design sensitivity over Calvo price nonadjustment; not a confidence interval or an estimated distribution.",
        "menu_count": len(menu),
        "invalid_cases": int(np.sum(~np.isfinite(losses))),
        "benchmark": "Best rule in the same finite menu, re-optimized with knowledge of each scenario.",
        "selected": selected,
        "oracle": oracle_rows,
    }
    (root / "results/eolie_robustness.json").write_text(json.dumps(robustness, indent=2) + "\n")
    summary = {
        "params": asdict(p),
        "derived_coefficients": coefficients(p),
        "source_replication": {
            "max_sd_difference_pp": max(abs(r["difference"]) for r in src),
            "max_relative_sd_difference_percent": max(
                abs(r["difference"] / r["published"]) * 100 for r in src
            ),
            "qualification": "First-order reconstruction from printed primitives and calibration; small table discrepancies remain. No source consumption-equivalent welfare replication claimed.",
        },
        "matched_shapes": matched,
        "optimized_best": op.sort_values("loss")
        .groupby(["rho", "kind"])
        .first()
        .reset_index()
        .to_dict(orient="records"),
        "robustness": robustness,
        "verification": checks,
        "seconds": time.perf_counter() - start,
    }
    (root / "results/eolie_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    from .activity import run as run_activity

    summary["activity"] = run_activity(root)
    from .refinement import run as run_refinement

    summary["refinement"] = run_refinement(root)
    summary["seconds"] = time.perf_counter() - start
    (root / "results/eolie_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    from .figures import make_figures

    make_figures(root)
    print(
        json.dumps(
            {
                "replication": summary["source_replication"],
                "matched": matched,
                "selected": selected,
                "seconds": summary["seconds"],
            },
            indent=2,
        ),
        flush=True,
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    run(args.root)
