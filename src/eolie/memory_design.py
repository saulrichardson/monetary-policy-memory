"""Choose memory length, policy gains, and inertia under a common rate budget.

The structural economy is unchanged. Policy-design comparisons include the
exact increment-rule endpoint and freely selected geometric decay. Rolling
windows are enumerated, so each plotted point is an independently retuned
policy rather than a mechanical change to one coefficient.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.linalg import ordqz, solve_discrete_lyapunov
from scipy.optimize import NonlinearConstraint, differential_evolution, minimize

from .model import Array, Params, Policy, Solution, impulse_responses, matrices, moments
from .tuning import RATE_CAP

KINDS = ("current", "rolling", "geometric")
IMPACT_BOUNDS = ((0.0001, 8.0), (0.0, 1.2))


def design_matrices(
    kind: str,
    rho: float,
    k_pi: float,
    k_x: float,
    params: Params = Params(),
    window: int = 12,
    decay: float = 11 / 13,
) -> tuple[Array, Array, tuple[str, ...]]:
    """Return impact-form descriptor matrices, including exact rho=1."""
    if kind not in (*KINDS, "accumulator") or not 0 <= rho <= 1:
        raise ValueError("Require a known signal and 0 <= rho <= 1")
    if window < 1 or int(window) != window or not (0 <= decay <= 1 if kind == "accumulator" else 0 <= decay < 1):
        raise ValueError("Require an integer positive window and 0 <= decay < 1")
    if not np.isfinite(k_pi + k_x) or k_pi < 0 or k_x < 0:
        raise ValueError("Require finite nonnegative feedback gains")
    base = Policy(
        rho=0,
        phi_pi=k_pi,
        phi_x=k_x,
        kind="geometric" if kind == "accumulator" else kind,
        window=int(window) if kind == "rolling" else 1,
        decay=decay if kind == "geometric" else 0,
    )
    n, m, names = matrices(params, base)
    n[-1, 3] = -rho
    if kind == "accumulator":
        ns = len(names)
        # h_t = delta*h_{t-1} + pi_t. Its gain remains finite at delta=1.
        n[4, ns+1] = 1
        n[4, 4] = decay
        n[-1, ns+1] = -k_pi
        n[-1, 4] = -k_pi*decay
        names = (*names[:4], "lag_inflation_accumulator")
    return n, m, names


def solve_design(
    kind: str,
    rho: float,
    k_pi: float,
    k_x: float,
    params: Params = Params(),
    window: int = 12,
    decay: float = 11 / 13,
) -> Solution:
    """Solve a policy with arbitrary memory and inertia, including rho=1.

    Inflation and rate observations are quarterly log deviations. The policy
    stores NaN normalized phi coefficients at rho=1; finite impact gains are
    its economically meaningful coefficients. Use :func:`design_matrices`
    when passing this solution into a constrained-episode solver.
    """
    n, m, names = design_matrices(kind, rho, k_pi, k_x, params, window, decay)
    ns = len(names)
    _, _, aa, bb, _, z = ordqz(n, m, sort="iuc", output="complex")
    roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
    stable = int(np.sum(abs(roots) < 1 - 1e-9))
    if stable != ns:
        raise ValueError(f"Policy has {stable} stable roots; expected {ns}")
    condition = float(np.linalg.cond(z[:ns, :ns]))
    if condition > 1e10:
        raise ValueError("Ill-conditioned policy graph")
    f = np.linalg.solve(z[:ns, :ns].T, z[ns:, :ns].T).T
    if np.max(abs(f.imag)) > 1e-8:
        raise ValueError("Nonreal equilibrium graph")
    f = f.real
    transition = n[:ns, :ns] + n[:ns, ns:] @ f
    b = np.zeros((ns, 3))
    b[:3] = np.diag([params.sd_z, params.sd_g, params.sd_m])
    covariance = solve_discrete_lyapunov(transition, b @ b.T)
    graph = np.vstack([np.eye(ns), f])
    residual = float(np.max(abs(n @ graph - m @ graph @ transition)))
    q = Policy(
        kind=kind,
        rho=float(rho),
        phi_pi=k_pi / (1 - rho) if rho < 1 else float("nan"),
        phi_x=k_x / (1 - rho) if rho < 1 else float("nan"),
        window=int(window) if kind == "rolling" else 1,
        decay=float(decay) if kind in ("geometric", "accumulator") else 0,
    )
    return Solution(
        params, q, transition, b, f[[1, 0, 2]], covariance, f, residual,
        float(max(abs(np.linalg.eigvals(transition)))), stable, condition, names,
    )


def evaluate_design(
    kind: str,
    rho: float,
    k_pi: float,
    k_x: float,
    *,
    params: Params = Params(),
    cap: float = RATE_CAP,
    window: int = 12,
    decay: float = 11 / 13,
) -> dict[str, Any]:
    """Evaluate stationary loss and rate feasibility in consistent units."""
    if abs(rho-1) < 1e-10:
        rho = 1.0
    s = solve_design(kind, rho, k_pi, k_x, params, window, decay)
    mm = moments(s)
    return {
        **asdict(s.policy), "k_pi": float(k_pi), "k_x": float(k_x), **mm,
        "rate_sd_cap": float(cap), "constraint_residual": mm["rate_sd"] - cap,
        "feasible": bool(mm["rate_sd"] <= cap + 2e-7),
        "equilibrium_residual": s.residual, "spectral_radius": s.spectral_radius,
        "signal_mean_age": (
            (window - 1) / 2 if kind == "rolling"
            else (decay / (1 - decay) if decay < 1 else None)
            if kind in ("geometric", "accumulator") else 0.0
        ),
        "gain_parameterization": "accumulated_inflation" if kind == "accumulator" else "normalized_average",
    }


def tune_design(
    kind: str,
    *,
    params: Params = Params(),
    cap: float = RATE_CAP,
    window: int = 12,
    decay: float | None = None,
    starts: list[dict[str, Any]] | None = None,
    global_check: bool = False,
    impact_bounds: tuple[tuple[float, float], tuple[float, float]] = IMPACT_BOUNDS,
    decay_max: float | None = None,
    thorough: bool = True,
) -> dict[str, Any]:
    """Jointly choose inertia, gains, and optionally geometric decay.

    ``decay=None`` optimizes geometric decay on [0, decay_max]; numeric decay
    holds it fixed. Windows must be enumerated outside this function. Starts
    are optional previously selected policy records, but a deterministic
    grid and multiple inertia values always provide independent candidates.
    Returns the selected row, optimizer diagnostics, and declared bounds.
    """
    began = time.perf_counter()
    if decay_max is None:
        decay_max = 1.0 if kind == "accumulator" else .98
    free_decay = kind in ("geometric", "accumulator") and decay is None
    bounds = [(0.0, 1.0), *impact_bounds] + ([(0.0, decay_max)] if free_decay else [])
    invalid = 0

    @lru_cache(maxsize=50000)
    def calc(v: tuple[float, ...]) -> dict[str, Any] | None:
        nonlocal invalid
        try:
            return evaluate_design(
                kind, *v[:3], params=params, cap=cap, window=window,
                decay=v[3] if free_decay else (decay if decay is not None else 0),
            )
        except (ValueError, np.linalg.LinAlgError):
            invalid += 1
            return None

    def objective(v: Array) -> float:
        row = calc(tuple(float(x) for x in v))
        return float(row["loss"]) if row is not None else 1e8

    def slack(v: Array) -> float:
        row = calc(tuple(float(x) for x in v))
        return float(cap - row["rate_sd"]) if row is not None else -1e4

    grid = []
    for rho in ([0.0, 0.5, 0.85, 1.0] if thorough else [0.5, 1.0]):
        for kpi in [0.1, 0.35, 0.8, 1.8, 4.0]:
            for kx in [0.025, 0.1, 0.25]:
                for delta in ([0.3, 0.8, 0.95] if free_decay else [0]):
                    v = np.array([rho, kpi, kx] + ([delta] if free_decay else []))
                    if slack(v) >= -2e-7:
                        grid.append((objective(v), v))
    grid.sort(key=lambda item: item[0])
    seeds = [v for _, v in grid[:4]]
    for rho in [0.0, 0.5, 0.85, 1.0]:
        candidates = [v for _, v in grid if abs(v[0] - rho) < 1e-12]
        if candidates:
            seeds.append(candidates[0])
    if free_decay:
        for delta in [0.3, 0.8, 0.95]:
            candidates = [v for _, v in grid if abs(v[3] - delta) < 1e-12]
            if candidates:
                seeds.append(candidates[0])
    for row in starts or []:
        seeds.append(np.array([row["rho"], row["k_pi"], row["k_x"]]
                              + ([row.get("decay", 0.8)] if free_decay else [])))
    # Starts may be infeasible; SLSQP is allowed to find a feasible approach.
    for rho in [0.7, 1.0]:
        seeds.append(np.array([rho, 0.6, 0.1] + ([0.85] if free_decay else [])))
    seeds = list({tuple(v): v for v in seeds}.values())
    outcomes = []
    candidates = []

    def local(v: Array, origin: str) -> None:
        x0 = np.array([np.clip(x, *bound) for x, bound in zip(v, bounds)])
        opt = minimize(
            objective, x0, method="SLSQP", bounds=bounds,
            constraints=[{"type": "ineq", "fun": slack}],
            options={"ftol": 3e-10, "maxiter": 220},
        )
        row = calc(tuple(float(x) for x in opt.x))
        feasible = row is not None and bool(row["feasible"])
        outcomes.append({"origin": origin, "start": x0.tolist(), "point": opt.x.tolist(),
                         "success": bool(opt.success), "feasible": feasible,
                         "loss": None if row is None else row["loss"],
                         "message": str(opt.message), "iterations": int(opt.nit)})
        if opt.success and feasible:
            candidates.append(row)

    for v in seeds:
        local(v, "multistart")
    de_record = None
    if global_check:
        de = differential_evolution(
            objective, bounds, constraints=NonlinearConstraint(slack, 0, np.inf),
            popsize=12, maxiter=150, tol=1e-7, atol=1e-8,
            rng=np.random.default_rng(20261202), polish=False, workers=1,
        )
        de_record = {"success": bool(de.success), "message": str(de.message),
                     "point": de.x.tolist(), "loss": float(de.fun), "iterations": int(de.nit)}
        local(de.x, "global_polish")
    if not candidates:
        raise ValueError(f"No converged feasible {kind} rule at cap={cap}: {outcomes}")
    best = min(candidates, key=lambda row: row["loss"])
    return {
        **best, "selection": "free_memory", "free_decay": free_decay,
        "bounds": [list(x) for x in bounds], "grid_feasible_count": len(grid),
        "converged_starts": len(candidates),
        "converged_loss_spread": max(r["loss"] for r in candidates) - best["loss"],
        "rho_at_upper_bound": bool(abs(best["rho"] - 1) < 1e-6),
        "impact_at_boundary": any(abs(best[key] - edge) < 1e-5
                                  for key, bound in zip(["k_pi", "k_x"], impact_bounds)
                                  for edge in bound),
        "decay_at_boundary": bool(free_decay and min(best["decay"],
                                                     decay_max-best["decay"]) < 1e-5),
        "optimizer_outcomes": outcomes, "global_search": de_record,
        "invalid_evaluations": invalid, "seconds": time.perf_counter()-began,
    }


def solve_record(row: dict[str, Any], params: Params = Params()) -> Solution:
    """Reconstruct the equilibrium represented by a selected policy row."""
    return solve_design(row["kind"], row["rho"], row["k_pi"], row["k_x"], params,
                        int(row.get("window", 12)), row.get("decay", 11/13))


def tune_fading(
    *, params: Params = Params(), cap: float = RATE_CAP,
    max_mean_age: float | None = None, starts: list[dict[str, Any]] | None = None,
    global_check: bool = False, thorough: bool = True,
    impact_bounds: tuple[tuple[float, float], tuple[float, float]] = IMPACT_BOUNDS,
) -> dict[str, Any]:
    """Tune fading memory in finite immediate-gain coordinates.

    Without a mean-age bound, delta=1 is included as the cumulative-price-level
    limit: h_t=h_{t-1}+pi_t. With a bound, return an ordinary normalized
    geometric policy record so existing constrained solvers can consume it.
    """
    converted = []
    for row in starts or []:
        item = dict(row)
        if item["kind"] == "geometric":
            item["k_pi"] *= 1-item["decay"]
        converted.append(item)
    bound = 1.0 if max_mean_age is None else max_mean_age/(1+max_mean_age)
    row = tune_design("accumulator", params=params, cap=cap, starts=converted,
                      global_check=global_check, thorough=thorough, decay_max=bound,
                      impact_bounds=impact_bounds)
    row["maximum_mean_age"] = max_mean_age
    row["immediate_inflation_gain"] = row["k_pi"]
    if max_mean_age is not None:
        row["kind"] = "geometric"
        row["k_pi"] /= 1-row["decay"]
        row["gain_parameterization"] = "normalized_average"
        row["signal_mean_age"] = row["decay"]/(1-row["decay"])
        row["phi_pi"] = row["k_pi"]/(1-row["rho"]) if row["rho"] < 1 else float("nan")
    return row


def plain_record(row: dict[str, Any]) -> dict[str, Any]:
    """Drop optimizer histories from flat tables while preserving diagnostics."""
    return {k: v for k, v in row.items() if not isinstance(v, (list, dict))}


def impulse_metrics(row: dict[str, Any], params: Params = Params()) -> dict[str, Any]:
    """Summarize one-source-SD markup path including infinite cumulative effects."""
    s = solve_record(row, params)
    totals = s.H @ np.linalg.solve(np.eye(len(s.T)) - s.T, s.B)
    irf = impulse_responses(s, 160)
    return {"kind": row["kind"], "window": row["window"], "decay": row["decay"],
            "cumulative_gap_pp_quarters": float(100*totals[1, 2]),
            "terminal_price_level_pp": float(100*totals[0, 2]),
            "inflation_impact_pp": float(400*irf[0, 0, 2]),
            "gap_impact_percent": float(100*irf[0, 1, 2]),
            "rate_impact_pp": float(400*irf[0, 2, 2]),
            "rate_peak_quarter": int(np.argmax(abs(irf[:, 2, 2])))}


def window_exit_accounting(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Measure the old-observation exit in rolling increment-rule responses.

    At t=n, the initial inflation observation leaves the window. For rho=1,
    delta-squared i equals k_pi*(pi[n]-pi[0])/n plus k_x*delta x. This is
    an exact policy accounting identity, not a separate causal experiment.
    """
    output = []
    for row in rows:
        n = int(row["window"])
        if n < 2 or abs(row["rho"]-1) > 1e-7:
            continue
        r = impulse_responses(solve_record(row), max(120, 2*n+10))[:, :, 2]
        dr = np.diff(np.r_[0, r[:, 2]])
        old = -400*row["k_pi"]*r[0, 0]/n
        new = 400*row["k_pi"]*r[n, 0]/n
        gap = 400*row["k_x"]*(r[n, 1]-r[n-1, 1])
        actual = 400*(dr[n]-dr[n-1])
        output.append({"window": n, "rate_peak_quarter": int(np.argmax(abs(r[:, 2]))),
                       "exit_quarter": n, "change_in_rate_increment": actual,
                       "exiting_observation_term": old, "entering_observation_term": new,
                       "gap_change_term": gap, "identity_error": actual-old-new-gap,
                       "maximum_positive_gap": float(100*r[:, 1].max()),
                       "positive_gap_peak_quarter": int(r[:, 1].argmax())})
    return pd.DataFrame(output)


def _dump(path: Path, data: Any) -> None:
    """Write readable JSON, replacing endpoint NaNs by JSON null."""
    def sanitize(x: Any) -> Any:
        if isinstance(x, dict):
            return {k: sanitize(v) for k, v in x.items()}
        if isinstance(x, (tuple, list)):
            return [sanitize(v) for v in x]
        if isinstance(x, float) and not np.isfinite(x):
            return None
        return x
    path.write_text(json.dumps(sanitize(data), indent=2) + "\n")


def profile_family(cap: float, *, max_window: int = 25,
                   warm: list[dict[str, Any]] | None = None,
                   thorough: bool = True) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Profile families, expanding gain bounds if any rolling point hits them.

    Inspecting every window prevents a bound-constrained nonwinner from
    hiding a better design at a longer memory. All families receive the
    enlarged domain at the affected cap. Physical lower bounds stay fixed.
    """
    impact_bounds = IMPACT_BOUNDS
    expansions = 0
    while True:
        current = tune_design("current", cap=cap, starts=warm, thorough=thorough,
                              impact_bounds=impact_bounds)
        profile = []
        previous = current
        for window in range(1, max_window+1):
            row = tune_design("rolling", cap=cap, window=window,
                              starts=[previous, current], thorough=thorough,
                              impact_bounds=impact_bounds)
            profile.append(row)
            previous = row
        rolling = min(profile, key=lambda r: r["loss"])
        geometric = tune_fading(cap=cap, starts=warm, thorough=thorough,
                                impact_bounds=impact_bounds)
        upper_hit = any(abs(row[key]-bound[1]) < 1e-5
                        for row in [current, *profile, geometric]
                        for key, bound in zip(["k_pi", "k_x"], impact_bounds))
        if not upper_hit:
            for row in [current, *profile, geometric]:
                row["impact_domain_expansions"] = expansions
            return [current, rolling, geometric], profile
        expansions += 1
        if expansions > 4:
            raise ValueError("Policy gains still hit upper bounds after four domain expansions")
        impact_bounds = tuple((a, 2*b) for a, b in impact_bounds)


def make_figures(root: Path, profiles: pd.DataFrame, frontier: pd.DataFrame,
                 selected: list[dict[str, Any]], fading_profile: pd.DataFrame,
                 practical_frontier: pd.DataFrame) -> None:
    """Render length, budget, and policy-path evidence."""
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    palette = {"current": "#2b3d4f", "rolling": "#d47c42", "geometric": "#14838a", "accumulator": "#8c559c"}
    names = {"current": "Current inflation", "rolling": "Rolling average", "geometric": "Fading, mean age at most 12q", "accumulator": "Fading, freely chosen decay"}
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.7), constrained_layout=True)
    center = profiles[np.isclose(profiles.cap_multiplier, 1)]
    axes[0].plot(center.window, center.loss, marker="o", ms=3, color=palette["rolling"])
    for row in selected:
        if row["kind"] != "rolling":
            axes[0].axhline(row["loss"], color=palette[row["kind"]],
                            ls="--", label=names[row["kind"]])
    axes[0].set(xlabel="Rolling window (quarters)", ylabel="Optimized stabilization loss",
                title="A. Choose how much history to keep")
    axes[0].set_ylim(min(row["loss"] for row in selected)-.08, center.loss.max()+.10)
    axes[0].legend(fontsize=8)
    for kind in frontier.kind.unique():
        q = frontier[frontier.kind == kind]
        axes[1].plot(q.cap_multiplier, q.gain_percent, "o-", color=palette[kind], label=names[kind])
    q = practical_frontier[practical_frontier.kind == "geometric"]
    axes[1].plot(q.cap_multiplier, q.gain_percent, "s--", color=palette["geometric"],
                 label="Fading, mean age at most 12q")
    axes[1].set(xlabel="Allowed rate SD / reference cap", ylabel="Gain over current inflation (%)",
                title="B. Retune all families at each budget")
    axes[1].legend(fontsize=8)
    for ext in ["pdf", "png"]:
        fig.savefig(root/f"figures/eolie_memory_design_frontier.{ext}", dpi=170)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.5, 3.7), constrained_layout=True)
    ax.plot(fading_profile.decay, fading_profile.loss, "o-", color=palette["geometric"], ms=4)
    ax.axvline(11/13, color="gray", ls=":", label="Original decay: mean age 5.5q")
    ax.axvline(12/13, color="#8c559c", ls="--", label="Practical bound: mean age 12q")
    ax.set(xlabel="Share of past inflation retained each quarter (decay)",
            ylabel="Optimized stabilization loss", title="Most long-memory gains arrive before the optimum")
    ax.legend(fontsize=8)
    for ext in ["pdf", "png"]:
        fig.savefig(root/f"figures/eolie_memory_design_decay.{ext}", dpi=170)
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6), constrained_layout=True)
    path_rows = []
    for row in selected:
        s = solve_record(row)
        r = impulse_responses(s, 81)[:, :, 2]
        real = 400*(r[:-1, 2]-r[1:, 0])
        price = 100*np.cumsum(r[:-1, 0])
        for ax, y in zip(axes.flat, [400*r[:-1, 0], 100*r[:-1, 1], real, price]):
            ax.plot(np.arange(40), y[:40], color=palette[row["kind"]], label=names[row["kind"]])
            ax.axhline(0, lw=.5, color="gray")
        for t in range(80):
            path_rows.append({"kind": row["kind"], "quarter": t, "inflation": 400*r[t,0],
                              "gap": 100*r[t,1], "rate": 400*r[t,2],
                              "expected_real_rate": real[t], "price_level": price[t]})
    for ax, title, units in zip(axes.flat,
                               ["Inflation", "Output gap", "Expected real rate", "Price level"],
                               ["Annualized log pp", "Percent", "Annualized log pp", "Percent"]):
        ax.set(title=title, xlabel="Quarters after markup shock", ylabel=units)
    axes[0,0].legend(fontsize=8)
    for ext in ["pdf", "png"]:
        fig.savefig(root/f"figures/eolie_memory_design_paths.{ext}", dpi=170)
    plt.close(fig)
    pd.DataFrame(path_rows).to_csv(root/"results/eolie_memory_design_paths.csv", index=False)


def run(root: Path, *, central_only: bool = False) -> dict[str, Any]:
    """Run the declared design search and a retuned six-point rate-cap frontier."""
    began = time.perf_counter()
    for directory in ["results", "figures"]:
        (root/directory).mkdir(exist_ok=True)
    central, profile = profile_family(RATE_CAP)
    # A boundary minimum expands the length domain; a declining endpoint does too.
    if central[1]["window"] >= 22 or profile[-1]["loss"] < profile[-2]["loss"]:
        prior = profile[-1]
        for window in range(26, 49):
            row = tune_design("rolling", cap=RATE_CAP, window=window, starts=[prior, central[1]])
            profile.append(row)
            prior = row
        central[1] = min(profile, key=lambda row: row["loss"])
    # Refine the selected candidates with seeded global searches.
    refined = []
    for row in central:
        refined.append(tune_design(row["kind"], window=row["window"], starts=[row], global_check=True))
    central = refined
    fixed = [tune_design("rolling", window=12), tune_design("geometric", decay=11/13)]
    for row in central:
        row["gain_percent"] = 100*(1-row["loss"]/central[0]["loss"])
        row["cap_multiplier"] = 1.0
    practical_fading = tune_fading(max_mean_age=12, starts=central, global_check=True)
    practical = [*central[:2], practical_fading]
    for row in practical:
        row["gain_percent"] = 100*(1-row["loss"]/central[0]["loss"])
    _dump(root/"results/eolie_memory_design_selected.json", {"selected": central, "practical_selected": practical})
    pd.DataFrame([plain_record(x) for x in central]).to_csv(root/"results/eolie_memory_design_selected.csv", index=False)
    comparison = [*practical, central[2]]
    pd.DataFrame([plain_record(x) for x in comparison]).to_csv(root/"results/eolie_memory_design_comparison.csv", index=False)
    pd.DataFrame([impulse_metrics(x) for x in comparison]).to_csv(root/"results/eolie_memory_design_impulse_metrics.csv", index=False)
    print("CENTRAL", json.dumps([plain_record(x) for x in central]), flush=True)
    rows = [{**row, "cap_multiplier": 1.0} for row in profile]
    frontier = list(central)
    practical_frontier = [{**r, "cap_multiplier": 1.0} for r in practical]
    profiles_all = [{"cap_multiplier": 1.0, "profile": profile}]
    if not central_only:
        for multiplier in [.5, .75, 1.25, 1.5, 2.0]:
            selected, local_profile = profile_family(RATE_CAP*multiplier,
                                                     max_window=max(x["window"] for x in profile),
                                                     warm=central, thorough=False)
            for row in selected:
                row["gain_percent"] = 100*(1-row["loss"]/selected[0]["loss"])
                row["cap_multiplier"] = multiplier
                frontier.append(row)
            practical_local = tune_fading(cap=RATE_CAP*multiplier, max_mean_age=12,
                                         starts=[practical_fading], thorough=False,
                                         impact_bounds=(
                                             (float(selected[0]["bounds"][1][0]), float(selected[0]["bounds"][1][1])),
                                             (float(selected[0]["bounds"][2][0]), float(selected[0]["bounds"][2][1])),
                                         ))
            practical_local["gain_percent"] = 100*(1-practical_local["loss"]/selected[0]["loss"])
            practical_local["cap_multiplier"] = multiplier
            practical_frontier.extend([*selected[:2], practical_local])
            rows.extend({**row, "cap_multiplier": multiplier} for row in local_profile)
            profiles_all.append({"cap_multiplier": multiplier, "profile": local_profile})
            print("CAP", multiplier, [(r["kind"],r["window"],r["decay"],r["rho"],r["loss"]) for r in selected], flush=True)
    flat = pd.DataFrame([plain_record(x) for x in rows])
    ff = pd.DataFrame([plain_record(x) for x in frontier]).sort_values(["cap_multiplier", "kind"])
    flat.to_csv(root/"results/eolie_memory_design_profiles.csv", index=False)
    window_exit_accounting(profile).to_csv(root/"results/eolie_memory_design_window_exit.csv", index=False)
    ff.to_csv(root/"results/eolie_memory_design_cap_frontier.csv", index=False)
    practical_flat = pd.DataFrame([plain_record(x) for x in practical_frontier]).sort_values(["cap_multiplier", "kind"])
    practical_flat.to_csv(root/"results/eolie_memory_design_practical_frontier.csv", index=False)
    fading_profile = [tune_design("accumulator", decay=float(delta), starts=[central[2]],
                                  thorough=False)
                      for delta in sorted({0, .25, .5, .7, .8, 11/13, .9, 12/13,
                                           .95, .975, .99, central[2]["decay"], 1.0})]
    fade_flat = pd.DataFrame([plain_record(x) for x in fading_profile])
    fade_flat.to_csv(root/"results/eolie_memory_design_decay_profile.csv", index=False)
    expanded = [tune_design(row["kind"], window=row["window"], starts=[row],
                            impact_bounds=((.00001,16),(0,2.4)), decay_max=.995)
                for row in central]
    summary = {"selected": central, "practical_selected": practical, "fixed_memory_reference": fixed,
               "expanded_domain": expanded, "frontier": frontier,
               "practical_frontier": practical_frontier, "fading_profile": fading_profile,
               "profiles": profiles_all, "max_window": max(x["window"] for x in profile),
               "params": asdict(Params()), "reference_rate_cap": RATE_CAP,
               "central_only": central_only, "seconds": time.perf_counter()-began,
               "scope": "Stationary linear equilibria; objective and all structural parameters unchanged. Each length and cap retunes inertia and gains. Global numerical checks are evidence, not certified global optimality."}
    _dump(root/"results/eolie_memory_design_summary.json", summary)
    make_figures(root, flat, ff, comparison, fade_flat, practical_flat)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--central-only", action="store_true")
    args = parser.parse_args()
    run(args.root.resolve(), central_only=args.central_only)
