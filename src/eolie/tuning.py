"""Joint policy tuning in rate smoothing and economically interpretable impacts.

The source model is unchanged. For rho < 1, impact gains k_pi and k_x map to
the original policy coefficients by dividing by 1-rho. This parameterization
keeps the immediate policy response bounded as smoothing approaches one.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from dataclasses import asdict, replace
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import NonlinearConstraint, differential_evolution, minimize

from .model import Params, Policy, moments, solve

IMPACT_BOUNDS = ((0.001, 4.0), (0.0, 0.6))
KINDS = ("current", "rolling", "geometric")
RATE_CAP = moments(solve())["rate_sd"]
Record = dict[str, Any]
Bounds = tuple[tuple[float, float], tuple[float, float]]


def policy_from_impacts(kind: str, rho: float, k_pi: float, k_x: float, window: int = 12) -> Policy:
    """Map immediate inflation and output responses into the source rate rule.

    Parameters
    ----------
    kind : {'current', 'rolling', 'geometric'}
        Inflation signal in the policy rule.
    rho : float
        Lagged interest-rate coefficient, in [0, 1).
    k_pi, k_x : float
        Immediate responses to the inflation signal and current output gap.
        The rule is i_t = rho*i_{t-1} + k_pi*m_t + k_x*x_t.
    window : int, optional
        Rolling observation count; for geometric memory, sets decay to
        (window-1)/(window+1), matching the rolling mean observation age.

    Returns
    -------
    Policy
        Source-compatible policy with phi_pi=k_pi/(1-rho) and the equivalent
        output coefficient. Current-inflation policies have window=1.

    Raises
    ------
    ValueError
        If smoothing is outside [0, 1), the family is unknown, or the window
        is not a positive integer.

    Notes
    -----
    Rho=1 is deliberately excluded: the limit is a rate-increment rule,
    not an interior choice in the source's parameter domain.
    """
    if not 0 <= rho < 1 or kind not in KINDS:
        raise ValueError("Require a known policy family and 0 <= rho < 1")
    if window < 1 or int(window) != window:
        raise ValueError("Require a positive integer memory window")
    return Policy(
        rho=float(rho),
        phi_pi=float(k_pi / (1 - rho)),
        phi_x=float(k_x / (1 - rho)),
        kind=kind,
        window=1 if kind == "current" else window,
        decay=(window - 1) / (window + 1) if kind == "geometric" else 0.0,
    )


def evaluate(
    kind: str,
    rho: float,
    k_pi: float,
    k_x: float,
    *,
    window: int = 12,
    output_weight: float = 1.0,
    rate_weight: float = 0.02,
    params: Params = Params(),
    cap: float = RATE_CAP,
) -> Record:
    """Solve one policy and expose moments, impacts, memory, and diagnostics.

    Parameters
    ----------
    kind, rho, k_pi, k_x, window
        Policy arguments described by :func:`policy_from_impacts`.
    output_weight, rate_weight : float, optional
        Stabilization-loss weights; the inflation variance weight is one.
    params : Params, optional
        Structural calibration, held fixed when tuning a policy.
    cap : float, optional
        Common rate-level SD limit in annualized percentage points.

    Returns
    -------
    dict
        Original policy coefficients, impact gains, stationary moments,
        equilibrium residual, stability diagnostics, cap feasibility, and
        inflation-signal/effective-filter mean ages in quarters.

    Raises
    ------
    ValueError
        If the policy specification or rational-expectations solution is
        inadmissible. Failed candidates are caught and recorded by tune().

    Notes
    -----
    Total mean age adds rho/(1-rho) to the inflation-signal mean age. It
    describes the inflation filter alone; output feedback has its own filter.
    """
    q = policy_from_impacts(kind, rho, k_pi, k_x, window)
    s = solve(params, q)
    mm = moments(s, output_weight, rate_weight)
    age = 0.0 if kind == "current" else (window - 1) / 2
    return {
        **asdict(q),
        "k_pi": float(k_pi),
        "k_x": float(k_x),
        **mm,
        "output_weight": output_weight,
        "rate_weight": rate_weight,
        "rate_sd_cap": cap,
        "feasible": mm["rate_sd"] <= cap + 1e-7,
        "constraint_residual": mm["rate_sd"] - cap,
        "equilibrium_residual": s.residual,
        "spectral_radius": s.spectral_radius,
        "stable_graph_condition": s.condition,
        "signal_mean_age": age,
        "total_inflation_filter_mean_age": age + rho / (1 - rho),
    }


def tune(
    kind: str,
    *,
    rho_max: float = 0.995,
    fixed_rho: float | None = None,
    impact_bounds: Bounds = IMPACT_BOUNDS,
    window: int = 12,
    output_weight: float = 1.0,
    rate_weight: float = 0.02,
    params: Params = Params(),
    cap: float = RATE_CAP,
    global_check: bool = False,
) -> Record:
    """Jointly tune smoothing and impact gains under a common rate-SD cap.

    Parameters
    ----------
    kind : {'current', 'rolling', 'geometric'}
        Policy family; its memory window is fixed within this search.
    rho_max : float, optional
        Upper smoothing bound, strictly below one. The lower bound is zero.
    fixed_rho : float or None, optional
        If supplied, optimize only the two impact gains at this smoothing.
    impact_bounds : tuple of two (float, float) pairs, optional
        Shared coefficient bounds for k_pi and k_x. Defaults match the old
        maximum impacts at rho=.8: inflation up to 4 and output up to .6.
    window : int, optional
        Rolling window or matched-mean-age geometric memory length.
    output_weight, rate_weight : float, optional
        Weights on output-gap and rate-level variance in stabilization loss.
    params : Params, optional
        Fixed structural calibration.
    cap : float, optional
        Annualized rate-level SD limit, shared across rule families.
    global_check : bool, optional
        Also run seeded differential evolution with the explicit nonlinear
        cap, followed by a constrained local polishing step.

    Returns
    -------
    dict
        Selected policy and moments, domains, boundary flags, grid evidence,
        every local optimizer outcome, optional global-search diagnostic,
        and runtime. Failed starts remain in the diagnostic list.

    Raises
    ------
    ValueError
        For invalid smoothing bounds or if no converged feasible candidate
        is found. This is not a proof that a policy family is infeasible.

    Notes
    -----
    A deterministic coarse grid supplies diverse starts, then SLSQP solves
    the constrained problem. Grid and global-search agreement are numerical
    evidence, not a certified global continuous optimum. An upper-rho-bound
    solution is reported explicitly, not called an interior optimum.
    """
    began = time.perf_counter()
    if not 0 <= rho_max < 1 or (fixed_rho is not None and not 0 <= fixed_rho < 1):
        raise ValueError("Smoothing bounds must lie in [0, 1)")
    rb = (0.0, rho_max) if fixed_rho is None else (fixed_rho, fixed_rho)
    bounds = (rb, *impact_bounds)
    invalid = 0

    @lru_cache(maxsize=30000)
    def calc(v: tuple[float, ...]) -> Record | None:
        nonlocal invalid
        try:
            return evaluate(
                kind,
                *v,
                window=window,
                output_weight=output_weight,
                rate_weight=rate_weight,
                params=params,
                cap=cap,
            )
        except (ValueError, np.linalg.LinAlgError):
            invalid += 1
            return None

    def loss(v: np.ndarray) -> float:
        row = calc(tuple(float(x) for x in v))
        return float(row["loss"]) if row is not None else 1e8

    def slack(v: np.ndarray) -> float:
        row = calc(tuple(float(x) for x in v))
        return float(cap - row["rate_sd"]) if row is not None else -1e4

    rs = (
        [fixed_rho]
        if fixed_rho is not None
        else sorted({0.0, min(0.4, rho_max), min(0.8, rho_max), min(0.95, rho_max), rho_max})
    )
    pis = np.geomspace(max(0.005, impact_bounds[0][0]), impact_bounds[0][1], 13)
    xs = sorted(
        {impact_bounds[1][0], *np.linspace(max(impact_bounds[1][0], 0.015), impact_bounds[1][1], 7)}
    )
    grid = []
    for rho in rs:
        for kpi in pis:
            for kx in xs:
                v = np.array([rho, kpi, kx], dtype=float)
                if slack(v) >= -1e-7:
                    grid.append((loss(v), v))
    grid.sort(key=lambda item: item[0])
    starts = [v for _, v in grid[:8]]
    for rho in rs:
        at_rho = [v for _, v in grid if abs(v[0] - rho) < 1e-10]
        if at_rho:
            starts.append(at_rho[0])
    # Feasible source-like starts and the known fixed-rho optima diversify the
    # search beyond whichever cells happen to win the coarse grid.
    for rho, pi, x in [(0.8, 0.3, 0.1), (0.8, 0.5, 0.05), (0.8, 2.0, 0.16), (rho_max, 0.1, 0.05)]:
        starts.append(
            np.array(
                [
                    fixed_rho if fixed_rho is not None else min(rho, rho_max),
                    np.clip(pi, *impact_bounds[0]),
                    np.clip(x, *impact_bounds[1]),
                ]
            )
        )
    starts = list({tuple(v): v for v in starts}.values())
    outcomes = []
    candidates = []

    def local(v: np.ndarray, origin: str) -> None:
        opt = minimize(
            loss,
            v,
            method="SLSQP",
            bounds=bounds,
            constraints=[{"type": "ineq", "fun": slack}],
            options={"ftol": 1e-10, "maxiter": 350},
        )
        row = calc(tuple(float(x) for x in opt.x))
        feasible = row is not None and bool(row["feasible"])
        outcomes.append(
            {
                "origin": origin,
                "start": v.tolist(),
                "point": opt.x.tolist(),
                "success": bool(opt.success),
                "feasible": feasible,
                "loss": None if row is None else row["loss"],
                "message": str(opt.message),
                "iterations": int(opt.nit),
            }
        )
        if opt.success and feasible:
            candidates.append(row)

    for v in starts:
        local(v, "deterministic_multistart")
    de_record = None
    if global_check:
        de = differential_evolution(
            loss,
            bounds,
            constraints=NonlinearConstraint(slack, 0, np.inf),
            popsize=18,
            maxiter=250,
            tol=1e-8,
            atol=1e-9,
            rng=np.random.default_rng(20261201),
            polish=False,
            workers=1,
        )
        de_record = {
            "success": bool(de.success),
            "message": str(de.message),
            "iterations": int(de.nit),
            "evaluations": int(de.nfev),
            "point": de.x.tolist(),
            "loss": float(de.fun),
        }
        local(de.x, "differential_evolution_polish")
    if not candidates:
        raise ValueError(f"No converged feasible candidate for {kind}: {outcomes}")
    best = min(candidates, key=lambda row: row["loss"])
    return {
        **best,
        "rho_max": rho_max,
        "fixed_rho": fixed_rho,
        "impact_bounds": [list(pair) for pair in impact_bounds],
        "rho_at_upper_bound": fixed_rho is None and abs(best["rho"] - rho_max) < 1e-6,
        "impact_at_boundary": any(
            abs(best[key] - edge) < 1e-6
            for key, pair in zip(["k_pi", "k_x"], impact_bounds)
            for edge in pair
        ),
        "grid_feasible_count": len(grid),
        "grid_best_loss": float(grid[0][0]) if grid else None,
        "converged_feasible_starts": len(candidates),
        "converged_loss_spread": float(max(row["loss"] for row in candidates) - best["loss"]),
        "invalid_evaluations": invalid,
        "optimizer_outcomes": outcomes,
        "global_search": de_record,
        "seconds": time.perf_counter() - began,
    }


def select_robust(
    losses: np.ndarray, rate_sds: np.ndarray, cap: float = RATE_CAP, central_index: int = 2
) -> Record:
    """Select a fixed feasible minimax-regret rule from a common finite menu.

    Parameters
    ----------
    losses, rate_sds : ndarray of shape (n_policy, n_scenario)
        Candidate stabilization losses and rate-level standard deviations.
        Nonfinite entries mark failed or inadmissible equilibrium solves.
    cap : float, optional
        Common rate-level SD limit, applied in every scenario.
    central_index : int, optional
        Column representing the nominal structural calibration.

    Returns
    -------
    dict
        Indices of nominal and robust selections, scenario oracle losses,
        all-scenario feasible count, and the complete admissibility and
        excess-loss arrays. Excess loss is regret only for feasible rules.

    Raises
    ------
    ValueError
        If shapes differ, a scenario has no feasible comparator, or no fixed
        policy is admissible across every scenario.
    """
    if losses.ndim != 2 or losses.shape != rate_sds.shape:
        raise ValueError("Losses and rates must be matching two-dimensional arrays")
    feasible = np.isfinite(losses) & np.isfinite(rate_sds) & (rate_sds <= cap + 1e-7)
    oracle = np.min(np.where(feasible, losses, np.inf), axis=0)
    all_feasible = feasible.all(axis=1)
    if not np.all(np.isfinite(oracle)) or not np.any(all_feasible):
        raise ValueError("The menu lacks a feasible oracle or fixed all-scenario rule")
    excess = losses / oracle - 1
    central = int(np.argmin(np.where(feasible[:, central_index], losses[:, central_index], np.inf)))
    robust = int(np.argmin(np.where(all_feasible, excess.max(axis=1), np.inf)))
    return {
        "central": central,
        "robust": robust,
        "oracle": oracle,
        "feasible": feasible,
        "all_feasible": all_feasible,
        "excess": excess,
        "all_scenario_feasible_count": int(all_feasible.sum()),
    }


def run_robustness(root: Path) -> Record:
    """Audit joint policy design under structural uncertainty in nested menus.

    Parameters
    ----------
    root : pathlib.Path
        Project root with the selected-policy and smoothing-profile outputs.
        Only new eolie_tuned_robust-prefixed results are written.

    Returns
    -------
    dict
        Coarse and finer menu selections, common cap, scenario-specific
        comparator losses, resolution diagnostics, and runtime.

    Notes
    -----
    The menus vary smoothing and both impact gains, include the exact rho=1
    increment-rule closure, and add previously selected nominal policies.
    The independent descriptor implementation evaluates all candidates.
    Finer candidates contain every coarse candidate. Minimax regret is exact
    within each finite menu, not over the continuous parameter domain.
    """
    from .mechanism import solve_impact_descriptor

    began = time.perf_counter()
    root = Path(root)
    (root / "results").mkdir(parents=True, exist_ok=True)
    alphas = [0.7, 0.75, 0.8, 0.85, 0.9]
    rhos = [0.0, 0.4, 0.8, 0.9, 0.95, 0.98, 0.995, 1.0]
    pi_coarse = [0.001, 0.02, 0.1, 0.2, 0.4, 0.6, 1.0, 1.5, 2.0, 3.0, 4.0]
    x_coarse = [0.0, 0.025, 0.05, 0.075, 0.1, 0.125, 0.15, 0.2, 0.3, 0.4, 0.6]
    pi_fine = sorted(set(pi_coarse) | set(np.linspace(0.05, 2.25, 45)))
    x_fine = sorted(set(x_coarse) | set(np.linspace(0.025, 0.225, 41)))
    extras: set[tuple[str, float, float, float]] = set()
    selection_file = root / "results/eolie_tuned_selected.json"
    closure_file = root / "results/eolie_mechanism_closure.json"
    input_hashes = {}
    for source in [selection_file, closure_file]:
        if not source.exists():
            raise FileNotFoundError(
                f"Missing {source.name}: run eolie.tuning, then eolie.mechanism, before robust-only"
            )
        input_hashes[source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
        for row in json.loads(source.read_text())["selected"]:
            extras.add(tuple([row["kind"], row["rho"], row["k_pi"], row["k_x"]]))
    coarse = {(k, r, pi, x) for k in KINDS for r in rhos for pi in pi_coarse for x in x_coarse}
    coarse |= extras
    finer = {
        (k, r, float(pi), float(x)) for k in KINDS for r in rhos for pi in pi_fine for x in x_fine
    } | coarse
    menu = sorted(finer)
    losses = np.full((len(menu), len(alphas)), np.inf)
    rates = np.full_like(losses, np.inf)
    invalid = 0
    for j, alpha in enumerate(alphas):
        p = replace(Params(), calvo=alpha)
        for i, (kind, rho, kpi, kx) in enumerate(menu):
            try:
                mm = moments(solve_impact_descriptor(kind, rho, kpi, kx, p))
                losses[i, j], rates[i, j] = mm["loss"], mm["rate_sd"]
            except (ValueError, np.linalg.LinAlgError):
                invalid += 1
        print("robust scenario", alpha, "policies", len(menu), flush=True)
    selections = []
    paths = []
    audits = []
    for name, mask in [
        ("coarse", np.array([q in coarse for q in menu])),
        ("finer", np.ones(len(menu), dtype=bool)),
    ]:
        indices = np.flatnonzero(mask)
        subloss, subrate = losses[mask], rates[mask]
        choice = select_robust(subloss, subrate)
        audits.append(
            {
                "menu": name,
                "menu_count": len(indices),
                "all_scenario_feasible_count": choice["all_scenario_feasible_count"],
                "oracle_losses": choice["oracle"].tolist(),
            }
        )
        for selection, idx in [
            ("nominal", choice["central"]),
            ("minimax_regret", choice["robust"]),
        ]:
            global_idx = int(indices[idx])
            kind, rho, kpi, kx = menu[global_idx]
            nominal = choice["central"]
            row = {
                "menu": name,
                "selection": selection,
                "policy_id": global_idx,
                "kind": kind,
                "rho": rho,
                "k_pi": kpi,
                "k_x": kx,
                "window": 1 if kind == "current" else 12,
                "decay": 11 / 13 if kind == "geometric" else 0.0,
                "phi_pi": kpi / (1 - rho) if rho < 1 else None,
                "phi_x": kx / (1 - rho) if rho < 1 else None,
                "rate_sd_cap": RATE_CAP,
                "central_loss": float(subloss[idx, 2]),
                "central_cost_percent": float(100 * (subloss[idx, 2] / subloss[nominal, 2] - 1)),
                "worst_excess_loss_percent": float(100 * choice["excess"][idx].max()),
                "max_rate_sd": float(subrate[idx].max()),
                "budget_violations": int((~choice["feasible"][idx]).sum()),
            }
            selections.append(row)
            for j, alpha in enumerate(alphas):
                paths.append(
                    {
                        "menu": name,
                        "selection": selection,
                        "calvo": alpha,
                        "loss": float(subloss[idx, j]),
                        "rate_sd": float(subrate[idx, j]),
                        "oracle_loss": float(choice["oracle"][j]),
                        "excess_loss_percent": float(100 * choice["excess"][idx, j]),
                        "feasible": bool(choice["feasible"][idx, j]),
                        "rate_sd_cap": RATE_CAP,
                    }
                )
    np.savez_compressed(
        root / "results/eolie_tuned_robust_arrays.npz",
        loss=losses,
        rate_sd=rates,
        kind=np.array([q[0] for q in menu]),
        policy=np.array([q[1:] for q in menu]),
        coarse_member=np.array([q in coarse for q in menu]),
        calvo=np.array(alphas),
    )
    pd.DataFrame(selections).to_csv(root / "results/eolie_tuned_robust_selected.csv", index=False)
    pd.DataFrame(paths).to_csv(root / "results/eolie_tuned_robust_paths.csv", index=False)
    out = {
        "rate_sd_cap": RATE_CAP,
        "calvo_scenarios": alphas,
        "meaning": "Exact finite-menu minimax-regret selection; rho=1 is the increment-rule closure. The same rate-SD cap must hold in every scenario.",
        "impact_bounds": [list(pair) for pair in IMPACT_BOUNDS],
        "rhos": rhos,
        "menus": audits,
        "input_sha256": input_hashes,
        "selected": selections,
        "invalid_cases": invalid,
        "seconds": time.perf_counter() - began,
    }
    (root / "results/eolie_tuned_robustness.json").write_text(json.dumps(out, indent=2) + "\n")
    return out


def refine_robustness(root: Path) -> Record:
    """Polish scenario oracles and fixed robust rules, then audit an enlarged menu.

    Parameters
    ----------
    root : pathlib.Path
        Root containing the completed coarse/finer robustness arrays.

    Returns
    -------
    dict
        Scenario-specific constrained oracle estimates, multistart epigraph
        solutions by family, and exact choices in the finite menu augmented
        by those continuous-search candidates.

    Notes
    -----
    The epigraph variable bounds every scenario's relative excess loss.
    All five rate-SD constraints are imposed jointly on one fixed policy.
    Continuous multistart estimates are diagnostic, not global certificates;
    the enlarged-menu selection remains an exact finite comparison.
    """
    from .mechanism import solve_impact_descriptor

    began = time.perf_counter()
    root = Path(root)
    with np.load(root / "results/eolie_tuned_robust_arrays.npz") as stored:
        kinds = stored["kind"].tolist()
        policies = stored["policy"].copy()
        old_loss = stored["loss"].copy()
        old_rate = stored["rate_sd"].copy()
        alphas = stored["calvo"].tolist()
    parameters = [replace(Params(), calvo=a) for a in alphas]
    domain = ((0.0, 1.0), *IMPACT_BOUNDS)
    logs = []
    extra: list[tuple[str, np.ndarray]] = []

    @lru_cache(maxsize=30000)
    def stats(kind: str, point: tuple[float, ...]) -> tuple[np.ndarray, np.ndarray]:
        ll, rr = [], []
        for p in parameters:
            try:
                mm = moments(solve_impact_descriptor(kind, *point, params=p))
                ll.append(mm["loss"])
                rr.append(mm["rate_sd"])
            except (ValueError, np.linalg.LinAlgError):
                ll.append(1e8)
                rr.append(1e4)
        return np.array(ll), np.array(rr)

    def point_stats(kind: str, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return stats(kind, tuple(float(x) for x in v[:3]))

    oracle_records = []
    for j, alpha in enumerate(alphas):
        for kind in KINDS:
            eligible = np.array([k == kind for k in kinds]) & (old_rate[:, j] <= RATE_CAP + 1e-7)
            ids = np.flatnonzero(eligible)
            starts = policies[ids[np.argsort(old_loss[ids, j])[:4]]]
            successes = []
            for start in starts:
                opt = minimize(
                    lambda v: point_stats(kind, v)[0][j],
                    start,
                    bounds=domain,
                    method="SLSQP",
                    constraints=[
                        {"type": "ineq", "fun": lambda v: RATE_CAP - point_stats(kind, v)[1][j]}
                    ],
                    options={"ftol": 1e-10, "maxiter": 250},
                )
                ll, rr = point_stats(kind, opt.x)
                ok = bool(opt.success and rr[j] <= RATE_CAP + 1e-7)
                logs.append(
                    {
                        "stage": "scenario_oracle",
                        "kind": kind,
                        "calvo": alpha,
                        "success": bool(opt.success),
                        "feasible": bool(rr[j] <= RATE_CAP + 1e-7),
                        "message": str(opt.message),
                        "point": opt.x.tolist(),
                        "loss": float(ll[j]),
                    }
                )
                if ok:
                    successes.append((float(ll[j]), opt.x))
            if not successes:
                raise ValueError(f"Oracle polishing failed for {kind}, Calvo={alpha}")
            loss, point = min(successes, key=lambda pair: pair[0])
            extra.append((kind, point))
            oracle_records.append(
                {
                    "kind": kind,
                    "calvo": alpha,
                    "rho": float(point[0]),
                    "k_pi": float(point[1]),
                    "k_x": float(point[2]),
                    "loss": loss,
                    "multistart_loss_spread": max(v[0] for v in successes) - loss,
                }
            )
    oracle = np.array(
        [min(row["loss"] for row in oracle_records if row["calvo"] == a) for a in alphas]
    )
    robust_records = []
    for kind in KINDS:
        eligible = np.array([k == kind for k in kinds]) & (old_rate <= RATE_CAP + 1e-7).all(axis=1)
        ids = np.flatnonzero(eligible)
        scores = (old_loss[ids] / oracle - 1).max(axis=1)
        starts = list(policies[ids[np.argsort(scores)[:6]]])
        for rho in [0.0, 0.4, 0.8, 0.9, 0.95, 0.98, 0.995, 1.0]:
            at = ids[abs(policies[ids, 0] - rho) < 1e-9]
            if len(at):
                best = at[np.argmin((old_loss[at] / oracle - 1).max(axis=1))]
                starts.append(policies[best])
        successes = []
        for start in starts:
            first = point_stats(kind, start)[0]
            v0 = np.r_[start, max(0.0, (first / oracle - 1).max())]

            def constraints(v: np.ndarray) -> np.ndarray:
                ll, rr = point_stats(kind, v)
                return np.r_[RATE_CAP - rr, v[3] - (ll / oracle - 1)]

            opt = minimize(
                lambda v: float(v[3]),
                v0,
                bounds=(*domain, (0.0, 100.0)),
                method="SLSQP",
                constraints=[{"type": "ineq", "fun": constraints}],
                options={"ftol": 1e-11, "maxiter": 350},
            )
            ll, rr = point_stats(kind, opt.x)
            regret = float((ll / oracle - 1).max())
            ok = bool(
                opt.success
                and (rr <= RATE_CAP + 1e-7).all()
                and np.min(constraints(opt.x)) >= -1e-7
            )
            logs.append(
                {
                    "stage": "fixed_robust_epigraph",
                    "kind": kind,
                    "success": bool(opt.success),
                    "feasible": bool((rr <= RATE_CAP + 1e-7).all()),
                    "message": str(opt.message),
                    "point": opt.x.tolist(),
                    "worst_regret": regret,
                }
            )
            if ok:
                successes.append((regret, opt.x[:3]))
        if not successes:
            raise ValueError(f"Epigraph polishing failed for {kind}")
        regret, point = min(successes, key=lambda pair: pair[0])
        extra.append((kind, point))
        ll, rr = point_stats(kind, point)
        robust_records.append(
            {
                "kind": kind,
                "rho": float(point[0]),
                "k_pi": float(point[1]),
                "k_x": float(point[2]),
                "worst_regret_percent": 100 * regret,
                "central_loss": float(ll[2]),
                "max_rate_sd": float(rr.max()),
                "multistart_regret_spread": max(v[0] for v in successes) - regret,
            }
        )
    new_loss = np.array([point_stats(k, v)[0] for k, v in extra])
    new_rate = np.array([point_stats(k, v)[1] for k, v in extra])
    ll = np.vstack([old_loss, new_loss])
    rr = np.vstack([old_rate, new_rate])
    kinds += [k for k, _ in extra]
    policies = np.vstack([policies, np.array([v for _, v in extra])])
    choices = select_robust(ll, rr)
    selections = []
    paths = []
    for label, idx in [("nominal", choices["central"]), ("minimax_regret", choices["robust"])]:
        kind = kinds[idx]
        rho, kpi, kx = policies[idx]
        solution = solve_impact_descriptor(kind, float(rho), float(kpi), float(kx))
        mm = moments(solution)
        selections.append(
            {
                "selection": label,
                "policy_id": int(idx),
                "kind": kind,
                "rho": float(rho),
                "k_pi": float(kpi),
                "k_x": float(kx),
                "window": 1 if kind == "current" else 12,
                "decay": 11 / 13 if kind == "geometric" else 0.0,
                "phi_pi": float(kpi / (1 - rho)) if rho < 1 else None,
                "phi_x": float(kx / (1 - rho)) if rho < 1 else None,
                **mm,
                "rate_sd_cap": RATE_CAP,
                "max_rate_sd": float(rr[idx].max()),
                "budget_violations": int((~choices["feasible"][idx]).sum()),
                "central_cost_percent": float(100 * (ll[idx, 2] / ll[choices["central"], 2] - 1)),
                "worst_excess_loss_percent": float(100 * choices["excess"][idx].max()),
                "equilibrium_residual": solution.residual,
                "spectral_radius": solution.spectral_radius,
            }
        )
        for j, a in enumerate(alphas):
            paths.append(
                {
                    "selection": label,
                    "calvo": a,
                    "loss": float(ll[idx, j]),
                    "rate_sd": float(rr[idx, j]),
                    "rate_sd_cap": RATE_CAP,
                    "oracle_loss": float(choices["oracle"][j]),
                    "excess_loss_percent": float(100 * choices["excess"][idx, j]),
                    "feasible": bool(choices["feasible"][idx, j]),
                }
            )
    np.savez_compressed(
        root / "results/eolie_tuned_robust_polished_arrays.npz",
        loss=ll,
        rate_sd=rr,
        kind=np.array(kinds),
        policy=policies,
        calvo=np.array(alphas),
    )
    pd.DataFrame(selections).to_csv(
        root / "results/eolie_tuned_robust_polished_selected.csv", index=False
    )
    pd.DataFrame(paths).to_csv(root / "results/eolie_tuned_robust_polished_paths.csv", index=False)
    pd.DataFrame(oracle_records).to_csv(
        root / "results/eolie_tuned_robust_oracles.csv", index=False
    )
    out = {
        "meaning": "Finite menu augmented with constrained multistart oracle and epigraph candidates; exact finite selection, not a certified continuous global optimum.",
        "rate_sd_cap": RATE_CAP,
        "menu_count": len(kinds),
        "additional_candidates": len(extra),
        "all_scenario_feasible_count": choices["all_scenario_feasible_count"],
        "selected": selections,
        "continuous_oracles": oracle_records,
        "continuous_robust_by_family": robust_records,
        "optimizer_outcomes": logs,
        "oracle_losses": choices["oracle"].tolist(),
        "oracle_improvement_after_adding_robust_candidates": float(
            np.max(oracle - choices["oracle"])
        ),
        "seconds": time.perf_counter() - began,
    }
    out["input_sha256"] = {
        "eolie_tuned_robust_arrays.npz": hashlib.sha256(
            (root / "results/eolie_tuned_robust_arrays.npz").read_bytes()
        ).hexdigest()
    }
    (root / "results/eolie_tuned_robust_polished.json").write_text(json.dumps(out, indent=2) + "\n")
    return out


def make_figures(root: Path) -> None:
    """Render joint-tuning and objective-sensitivity figures from saved tables.

    Parameters
    ----------
    root : pathlib.Path
        Project root containing complete eolie_tuned CSV outputs. Four files,
        paired PDF/PNG exports for two figures, are written under figures.

    Returns
    -------
    None
        Saves figures with explicit shared-cap, objective, and boundary labels.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {"current": "#263C50", "rolling": "#B86837", "geometric": "#168A87"}
    labels = {
        "current": "Current inflation",
        "rolling": "12-quarter rolling",
        "geometric": "Matched-age fading average",
    }
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    (root / "figures").mkdir(parents=True, exist_ok=True)
    selected = pd.read_csv(root / "results/eolie_tuned_selected.csv")
    profile = pd.read_csv(root / "results/eolie_tuned_rho_profiles.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.1), layout="constrained")
    for j, kind in enumerate(KINDS):
        values = [
            float(selected[(selected.selection == s) & (selected.kind == kind)].loss.iloc[0])
            for s in ["fixed_rho", "matched_total_age", "joint"]
        ]
        axes[0].bar(
            np.arange(3) + (j - 1) * 0.24, values, 0.23, color=colors[kind], label=labels[kind]
        )
        q = profile[profile.kind == kind]
        axes[1].plot(1 - q.rho_max, q.loss, marker="o", color=colors[kind], label=labels[kind])
    axes[0].set_xticks(
        range(3),
        ["Fixed smoothing\nρ=.8", "Same inflation\nfilter mean age", "Joint tuning\nρ≤.995"],
    )
    axes[0].set_ylabel("Quadratic stabilization loss")
    axes[0].set_title("A. A stronger current-inflation benchmark")
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].set_xscale("log")
    axes[1].invert_xaxis()
    axes[1].set_xlabel("1 − upper bound on ρ (toward increment-rule limit →)")
    axes[1].set_ylabel("Best loss found under the common rate-SD cap")
    axes[1].set_title("B. Every family selects the upper smoothing bound")
    fig.savefig(root / "figures/eolie_tuned_comparison.pdf", bbox_inches="tight")
    fig.savefig(root / "figures/eolie_tuned_comparison.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    frontier = pd.read_csv(root / "results/eolie_tuned_objective_frontier.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    base = frontier[frontier.kind == "current"].set_index("output_weight").loss
    for kind in KINDS:
        q = frontier[frontier.kind == kind].sort_values("output_weight")
        axes[0].plot(
            q.output_gap_sd, q.inflation_sd, marker="o", color=colors[kind], label=labels[kind]
        )
        if kind != "current":
            gain = [100 * (1 - row.loss / base.loc[row.output_weight]) for row in q.itertuples()]
            axes[1].plot(q.output_weight, gain, marker="o", color=colors[kind], label=labels[kind])
    axes[0].set_xlabel("Output-gap standard deviation (%)")
    axes[0].set_ylabel("Inflation standard deviation (annualized pp)")
    axes[0].set_title("A. Retuning traces the inflation–activity tradeoff")
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].set_xscale("log")
    axes[1].set_xlabel("Weight on output-gap variance (λₓ)")
    axes[1].set_ylabel("Loss reduction relative to retuned current rule (%)")
    axes[1].set_title("B. Kernel ranking depends on the objective")
    axes[1].legend(frameon=False, fontsize=8)
    fig.savefig(root / "figures/eolie_tuned_frontier.pdf", bbox_inches="tight")
    fig.savefig(root / "figures/eolie_tuned_frontier.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_robust_figure(root: Path) -> None:
    """Plot final robust policy regret and all-scenario rate-budget feasibility.

    Parameters
    ----------
    root : pathlib.Path
        Project root containing eolie_tuned_robust_polished_paths.csv.

    Returns
    -------
    None
        Writes eolie_tuned_robustness.pdf and .png. Nominal excess losses
        outside the admissible set are excluded from the regret panel.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    frame = pd.read_csv(root / "results/eolie_tuned_robust_polished_paths.csv")
    (root / "figures").mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for selection, label, color in [
        ("nominal", "Chosen for central calibration", "#B86837"),
        ("minimax_regret", "Chosen for structural uncertainty", "#168A87"),
    ]:
        rows = frame[frame.selection == selection].sort_values("calvo")
        good = rows[rows.feasible]
        axes[0].plot(
            good.calvo, good.excess_loss_percent, marker="o", lw=2, color=color, label=label
        )
        axes[1].plot(rows.calvo, rows.rate_sd, marker="o", lw=2, color=color, label=label)
        bad = rows[~rows.feasible]
        if len(bad):
            axes[1].scatter(
                bad.calvo,
                bad.rate_sd,
                marker="x",
                s=95,
                color="#B32222",
                zorder=5,
                label="Exceeds common rate-SD cap",
            )
    axes[0].set_title("A. Robust rule balances regret at the two extremes")
    axes[0].set_ylabel("Loss above scenario-specific oracle (%)")
    axes[1].set_title("B. Its common rate-volatility budget holds throughout")
    axes[1].set_ylabel("Interest-rate level SD (annualized pp)")
    axes[1].axhline(RATE_CAP, color="#666666", ls="--", lw=1, label="Common rate-SD cap")
    for ax in axes:
        ax.set_xlabel("Quarterly probability of leaving a price unchanged (α)")
        ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(root / "figures/eolie_tuned_robustness.pdf", bbox_inches="tight")
    fig.savefig(root / "figures/eolie_tuned_robustness.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def run(root: Path, quick: bool = False) -> Record:
    """Save the main joint comparison, smoothing profiles, and weight frontier.

    Parameters
    ----------
    root : pathlib.Path
        Project output root. Only new eolie_tuned-prefixed artifacts are used.
    quick : bool, optional
        Save selected primary policies first and skip the extended audits.

    Returns
    -------
    dict
        Selected policies and, for full runs, smoothing, domain, and objective
        sensitivity audits. Existing baseline artifacts are untouched.
    """
    began = time.perf_counter()
    root = Path(root)
    (root / "results").mkdir(parents=True, exist_ok=True)
    rows = []
    for selection in ["fixed_rho", "joint", "matched_total_age"]:
        for kind in KINDS:
            fixed = (
                None
                if selection == "joint"
                else (19 / 21 if selection == "matched_total_age" and kind == "current" else 0.8)
            )
            row = tune(kind, fixed_rho=fixed, global_check=selection == "joint" and not quick)
            row["selection"] = selection
            rows.append(row)
            print(
                selection,
                kind,
                {k: row[k] for k in ["rho", "k_pi", "k_x", "loss", "rate_sd"]},
                flush=True,
            )
            (root / "results/eolie_tuned_selected.json").write_text(
                json.dumps({"rate_sd_cap": RATE_CAP, "selected": rows}, indent=2) + "\n"
            )
    out: Record = {"rate_sd_cap": RATE_CAP, "selected": rows}
    if not quick:
        profiles = []
        for bound in [0.8, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999, 0.9999]:
            for kind in KINDS:
                row = tune(kind, rho_max=bound)
                profiles.append(row)
                print("rho profile", bound, kind, row["loss"], flush=True)
        expanded = [
            tune(kind, impact_bounds=((0.0001, 8.0), (0.0, 1.2)), global_check=True)
            for kind in KINDS
        ]
        weights = []
        for weight in [0.048, 0.25, 1.0, 2.0, 4.0]:
            for kind in KINDS:
                row = tune(kind, output_weight=weight, impact_bounds=((0.0001, 8.0), (0.0, 1.2)))
                weights.append(row)
                print("weight", weight, kind, row["loss"], flush=True)
        out.update(
            {"rho_profiles": profiles, "expanded_domain": expanded, "objective_frontier": weights}
        )
        for name, table in [
            ("rho_profiles", profiles),
            ("expanded_domain", expanded),
            ("objective_frontier", weights),
        ]:
            pd.DataFrame(
                [{k: v for k, v in row.items() if not isinstance(v, (dict, list))} for row in table]
            ).to_csv(root / f"results/eolie_tuned_{name}.csv", index=False)
    out["seconds"] = time.perf_counter() - began
    (root / "results/eolie_tuned_summary.json").write_text(json.dumps(out, indent=2) + "\n")
    pd.DataFrame(
        [{k: v for k, v in row.items() if not isinstance(v, (dict, list))} for row in rows]
    ).to_csv(root / "results/eolie_tuned_selected.csv", index=False)
    if not quick:
        make_figures(root)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--robust-only", action="store_true")
    args = parser.parse_args()
    if args.robust_only:
        run_robustness(args.root)
        refine_robustness(args.root)
        make_robust_figure(args.root)
    else:
        run(args.root, args.quick)
