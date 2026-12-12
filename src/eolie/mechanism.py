"""Explain policy-memory comparisons and independently audit their limits.

Policies are selected against the full shock distribution. Shock accounting
then decomposes those same policies; it never uses a different shock-specific
policy oracle. Internal units and shock order follow ``eolie.model``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.linalg import ordqz, solve_discrete_lyapunov
from scipy.linalg import solve as dense_solve
from scipy.optimize import least_squares, minimize

from .model import (
    Params,
    Policy,
    Solution,
    coefficients,
    covariance_by_shock,
    impulse_responses,
    matrices,
    moments,
    solve,
)

SHOCKS = ("productivity", "government_spending", "markup")
KINDS = ("current", "rolling", "geometric")
SCALES = np.array([400.0, 100.0, 400.0])
COLORS = {"current": "#293f50", "rolling": "#127d8a", "geometric": "#ca8648"}


def shock_accounting(
    solution: Solution, output_weight: float = 1.0, rate_weight: float = 0.02
) -> list[dict[str, float | str]]:
    """Decompose a fixed policy's stationary variances and objective by shock.

    Independence makes the outcome covariance additive. Consequently the
    quadratic objective is additive too, even though standard deviations are
    not. Returned variances use the manuscript's displayed units.
    """
    covariances = covariance_by_shock(solution)
    variances = np.diagonal(covariances, axis1=1, axis2=2) * SCALES**2
    losses = variances @ np.array([1.0, output_weight, rate_weight])
    return [
        {
            "shock": shock,
            "inflation_variance": float(v[0]),
            "gap_variance": float(v[1]),
            "rate_variance": float(v[2]),
            "loss": float(loss),
            "loss_share": float(loss / losses.sum()),
        }
        for shock, v, loss in zip(SHOCKS, variances, losses)
    ]


def memory_ages(policy: Policy) -> dict[str, float | None]:
    """Return normalized filter mean ages, when the rate filter is summable.

    Output feedback is filtered only by inertia. The inflation average adds
    its own mean age. At the increment-rule limit there is no finite mean age
    or finite normalized long-run gain for the policy filter.
    """
    added = 0.0
    if policy.kind == "rolling":
        added = (policy.window - 1) / 2
    elif policy.kind == "geometric":
        added = policy.decay / (1 - policy.decay)
    inertia = policy.rho / (1 - policy.rho) if policy.rho < 1 else None
    return {
        "added_inflation_age": added,
        "output_feedback_age": inertia,
        "total_inflation_age": None if inertia is None else inertia + added,
    }


def solve_impact_descriptor(
    kind: str,
    rho: float,
    k_pi: float,
    k_x: float,
    params: Params = Params(),
    window: int = 12,
) -> Solution:
    """Independently solve the impact-gain descriptor, including rho exactly 1.

    The policy row is ``i[t] - rho*i[t-1] - k_pi*A[t] - k_x*x[t] = 0``.
    Construction starts with the core non-inertial descriptor and changes only
    its lagged-rate coefficient. At rho=1 the result is an increment rule.
    ``policy.phi_pi`` and ``phi_x`` are NaN there because no finite normalized
    coefficients represent positive impacts at the endpoint.
    """
    if not 0 <= rho <= 1:
        raise ValueError("The audit domain is 0 <= rho <= 1")
    base = Policy(
        rho=0.0,
        phi_pi=k_pi,
        phi_x=k_x,
        kind=kind,
        window=1 if kind == "current" else window,
        decay=(window - 1) / (window + 1) if kind == "geometric" else 0.0,
    )
    n, m, names = matrices(params, base)
    n[-1, 3] = -rho
    ns = len(names)
    _, _, aa, bb, _, z = ordqz(n, m, sort="iuc", output="complex")
    roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
    stable = int(np.sum(abs(roots) < 1 - 1e-9))
    if stable != ns:
        raise ValueError(f"Increment/impact rule has {stable} stable roots; expected {ns}")
    condition = float(np.linalg.cond(z[:ns, :ns]))
    if condition > 1e10:
        raise ValueError("Ill-conditioned impact-rule graph")
    f = np.linalg.solve(z[:ns, :ns].T, z[ns:, :ns].T).T
    if np.max(abs(f.imag)) > 1e-8:
        raise ValueError("Nonreal impact-rule graph")
    f = f.real
    transition = n[:ns, :ns] + n[:ns, ns:] @ f
    b = np.zeros((ns, 3))
    b[:3] = np.diag([params.sd_z, params.sd_g, params.sd_m])
    h = f[[1, 0, 2]]
    covariance = solve_discrete_lyapunov(transition, b @ b.T)
    graph = np.vstack([np.eye(ns), f])
    residual = float(np.max(abs(n @ graph - m @ graph @ transition)))
    policy = replace(
        base,
        rho=rho,
        phi_pi=k_pi / (1 - rho) if rho < 1 else float("nan"),
        phi_x=k_x / (1 - rho) if rho < 1 else float("nan"),
    )
    return Solution(
        params,
        policy,
        transition,
        b,
        h,
        covariance,
        f,
        residual,
        float(max(abs(np.linalg.eigvals(transition)))),
        stable,
        condition,
        names,
    )


def filter_checks() -> dict[str, float]:
    """Verify exact filter exchange and distinguish matching only mean age."""
    a = Policy(kind="geometric", decay=0.6, rho=0.8, phi_x=0.0)
    b = replace(a, rho=0.6, decay=0.8)
    exact = float(
        np.max(abs(impulse_responses(solve(policy=a)) - impulse_responses(solve(policy=b))))
    )
    with_x = float(
        np.max(
            abs(
                impulse_responses(solve(policy=replace(a, phi_x=0.5)))
                - impulse_responses(solve(policy=replace(b, phi_x=0.5)))
            )
        )
    )
    current = Policy(rho=19 / 21, phi_x=0.0)
    rolling = Policy(kind="rolling", window=12, rho=0.8, phi_x=0.0)
    matched = float(
        np.max(
            abs(impulse_responses(solve(policy=current)) - impulse_responses(solve(policy=rolling)))
        )
    )
    current_age = memory_ages(current)["total_inflation_age"]
    rolling_age = memory_ages(rolling)["total_inflation_age"]
    assert current_age is not None and rolling_age is not None
    ages = abs(current_age - rolling_age)
    normalized = Policy(kind="rolling", window=12, rho=0.9, phi_pi=7.0, phi_x=0.6)
    impact = solve_impact_descriptor("rolling", 0.9, 0.7, 0.06)
    descriptor = float(
        np.max(abs(impulse_responses(solve(policy=normalized)) - impulse_responses(impact)))
    )
    return {
        "zero_output_feedback_swap_max_irf_error": exact,
        "positive_output_feedback_swap_max_irf_difference": with_x,
        "matched_mean_age_error": float(ages),
        "matched_mean_age_max_irf_difference": matched,
        "independent_impact_descriptor_max_irf_error": descriptor,
    }


def price_level_identity_error(
    solution: Solution, k_pi: float, k_x: float, horizon: int = 160
) -> float:
    """Check the increment rule as a filtered price-level feedback identity.

    With zero inherited histories, summing the increment rule gives the rate
    as k_pi times the same filter applied to the cumulative inflation level,
    plus k_x times cumulative output gaps. All three shocks are checked.
    """
    if solution.policy.rho != 1:
        raise ValueError("Price-level identity applies to the increment endpoint")
    paths = impulse_responses(solution, horizon)
    levels = np.cumsum(paths[:, 0], axis=0)
    weights = np.ones(1)
    if solution.policy.kind == "rolling":
        weights = np.ones(solution.policy.window) / solution.policy.window
    elif solution.policy.kind == "geometric":
        delta = solution.policy.decay
        weights = (1 - delta) * delta ** np.arange(horizon)
    averaged_levels = np.column_stack(
        [np.convolve(levels[:, j], weights)[:horizon] for j in range(3)]
    )
    implied_rates = k_pi * averaged_levels + k_x * np.cumsum(paths[:, 1], axis=0)
    return float(np.max(abs(paths[:, 2] - implied_rates)))


def _policy(row: dict[str, Any]) -> Policy:
    fields = {key: row[key] for key in ("rho", "phi_pi", "phi_x", "kind", "window", "decay")}
    if row["rho"] == 1:
        fields["phi_pi"] = fields["phi_x"] = float("nan")
    return Policy(**fields)


def _solution(row: dict[str, Any], params: Params = Params()) -> Solution:
    if row["rho"] == 1:
        return solve_impact_descriptor(row["kind"], 1.0, row["k_pi"], row["k_x"], params)
    return solve(params, _policy(row))


def tune_increment(
    kind: str,
    *,
    params: Params = Params(),
    cap: float | None = None,
    output_weight: float = 1.0,
    rate_weight: float = 0.02,
    bounds: tuple[tuple[float, float], tuple[float, float]] = ((0.001, 4.0), (0.0, 0.6)),
) -> dict[str, Any]:
    """Tune the exact rate-increment endpoint with an independent descriptor.

    A coarse feasible grid and multiple constrained local starts audit the
    two impact gains. The rule is a well-defined boundary extension of the
    normalized source family, not a finite normalized-coefficient optimum.
    """
    cap = moments(solve())["rate_sd"] if cap is None else cap
    cache: dict[tuple[float, float], dict[str, float] | None] = {}

    def evaluate(v: np.ndarray) -> dict[str, float] | None:
        key = (float(v[0]), float(v[1]))
        if key not in cache:
            try:
                solution = solve_impact_descriptor(kind, 1.0, *key, params)
                cache[key] = {
                    **moments(solution, output_weight, rate_weight),
                    "equilibrium_residual": solution.residual,
                    "spectral_radius": solution.spectral_radius,
                }
            except (ValueError, np.linalg.LinAlgError):
                cache[key] = None
        return cache[key]

    def objective(v: np.ndarray) -> float:
        result = evaluate(v)
        return 1e8 if result is None else result["loss"]

    def slack(v: np.ndarray) -> float:
        result = evaluate(v)
        return -1e4 if result is None else cap - result["rate_sd"]

    grid = [
        np.array([pi, x])
        for pi in np.geomspace(max(bounds[0][0], 0.005), bounds[0][1], 18)
        for x in np.linspace(bounds[1][0], bounds[1][1], 16)
    ]
    feasible = sorted((v for v in grid if slack(v) >= 0), key=objective)
    starts = feasible[:8] + [np.array(v) for v in [(0.5, 0.1), (1.5, 0.15), (3.0, 0.3)]]
    outcomes, candidates = [], []
    for start in starts:
        opt = minimize(
            objective,
            start,
            method="SLSQP",
            bounds=bounds,
            constraints=[{"type": "ineq", "fun": slack}],
            options={"ftol": 1e-11, "maxiter": 250},
        )
        good = bool(opt.success and slack(opt.x) >= -1e-7)
        outcomes.append(
            {
                "start": start.tolist(),
                "point": opt.x.tolist(),
                "success": bool(opt.success),
                "feasible": slack(opt.x) >= -1e-7,
                "loss": objective(opt.x),
                "message": str(opt.message),
            }
        )
        if good:
            candidates.append(opt)
    if not candidates:
        raise ValueError(f"No converged feasible increment-rule candidate for {kind}")
    best = min(candidates, key=lambda r: r.fun)
    result = evaluate(best.x)
    assert result is not None
    selected_solution = solve_impact_descriptor(
        kind, 1.0, float(best.x[0]), float(best.x[1]), params
    )
    return {
        "selection": "joint_closure",
        "kind": kind,
        "rho": 1.0,
        "k_pi": float(best.x[0]),
        "k_x": float(best.x[1]),
        "phi_pi": None,
        "phi_x": None,
        "window": 1 if kind == "current" else 12,
        "decay": 11 / 13 if kind == "geometric" else 0.0,
        **result,
        "rate_sd_cap": cap,
        "constraint_residual": result["rate_sd"] - cap,
        "impact_bounds": bounds,
        "impact_at_boundary": any(abs(best.x[j] - b) < 1e-6 for j in range(2) for b in bounds[j]),
        "converged_starts": len(candidates),
        "multistart_loss_spread": float(
            max(r.fun for r in candidates) - min(r.fun for r in candidates)
        ),
        "filtered_price_level_identity_error": price_level_identity_error(
            selected_solution, float(best.x[0]), float(best.x[1])
        ),
        "optimizer_outcomes": outcomes,
        "interpretation": "Exact increment-rule boundary extension; normalized phi coefficients and finite filter mean age do not exist here.",
    }


def _selected(root: Path) -> list[dict[str, Any]]:
    source = json.loads((root / "results/eolie_activity_summary.json").read_text())
    rows = [{**row, "selection": "fixed_rho"} for row in source["primary_comparison"]]
    newer = root / "results/eolie_tuned_selected.json"
    if newer.exists():
        saved = json.loads(newer.read_text())
        candidates = saved if isinstance(saved, list) else saved["selected"]
        rows = [row for row in rows if row["selection"] not in {r["selection"] for r in candidates}]
        rows.extend(candidates)
    return rows


def build_accounting(rows: list[dict[str, Any]]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build fixed-policy shock accounting, contrasts, and displayed-unit IRFs."""
    accounting, irfs, contrasts = [], [], []
    for row in rows:
        policy = _policy(row)
        solution = _solution(row)
        prefix = {"selection": row["selection"], **asdict(policy), **memory_ages(policy)}
        for shock in shock_accounting(solution):
            accounting.append({**prefix, **shock})
        paths = impulse_responses(solution, horizon=120) * SCALES[None, :, None]
        for t, outcomes in enumerate(paths):
            for j, shock in enumerate(SHOCKS):
                irfs.append(
                    {
                        "selection": row["selection"],
                        "kind": policy.kind,
                        "quarter": t,
                        "shock": shock,
                        "inflation": outcomes[0, j],
                        "gap": outcomes[1, j],
                        "rate": outcomes[2, j],
                    }
                )
    frame = pd.DataFrame(accounting)
    for label, group in frame.groupby("selection"):
        baseline = group[group.kind == "current"].set_index("shock")
        if len(baseline) != 3:
            continue
        for kind in ("rolling", "geometric"):
            alternative = group[group.kind == kind].set_index("shock")
            if len(alternative) != 3:
                continue
            total_gain = baseline.loss.sum() - alternative.loss.sum()
            for shock in SHOCKS:
                gain = baseline.loc[shock, "loss"] - alternative.loc[shock, "loss"]
                contrasts.append(
                    {
                        "selection": label,
                        "alternative": kind,
                        "shock": shock,
                        "loss_reduction": gain,
                        "share_of_total_reduction": gain / total_gain
                        if abs(total_gain) > 1e-12
                        else np.nan,
                        "total_loss_reduction": total_gain,
                        "total_reduction_percent": 100 * total_gain / baseline.loss.sum(),
                    }
                )
    return frame, pd.DataFrame(contrasts), pd.DataFrame(irfs)


def endpoint_audit(rows: list[dict[str, Any]], cap: float) -> list[dict[str, Any]]:
    """Approach the increment limit at fixed impacts from joint chosen rules."""
    output = []
    for row in rows:
        if row["selection"] != "joint":
            continue
        policy = _policy(row)
        k_pi = row.get("k_pi", (1 - policy.rho) * policy.phi_pi)
        k_x = row.get("k_x", (1 - policy.rho) * policy.phi_x)
        limit = solve_impact_descriptor(policy.kind, 1.0, k_pi, k_x)
        limiting_irf = impulse_responses(limit, 200)
        for rho in sorted(set([policy.rho, 0.99, 0.995, 0.999, 0.9999, 1.0])):
            s = solve_impact_descriptor(policy.kind, rho, k_pi, k_x)
            output.append(
                {
                    "kind": policy.kind,
                    "rho": rho,
                    "k_pi": k_pi,
                    "k_x": k_x,
                    **moments(s),
                    "cap": cap,
                    "cap_feasible": moments(s)["rate_sd"] <= cap + 1e-7,
                    "equilibrium_residual": s.residual,
                    "spectral_radius": s.spectral_radius,
                    "max_irf_distance_from_increment_limit": float(
                        np.max(abs(impulse_responses(s, 200) - limiting_irf))
                    ),
                    "meaning": "Fixed impacts, varying inertia; endpoint is a distinct increment-rule limit, not a new optimum.",
                }
            )
    return output


def impulse_diagnostics(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Measure timing and cumulative effects using the same selected policies.

    Infinite cumulative responses use the stable resolvent, not an arbitrary
    truncated horizon. A cumulative output gap has percentage-point-quarter
    units; it differs from the variance objective used to select the rule.
    """
    output = []
    for row in rows:
        solution = _solution(row)
        response = impulse_responses(solution, 160) * SCALES[None, :, None]
        total = solution.H @ np.linalg.solve(np.eye(len(solution.T)) - solution.T, solution.B)
        discounted = solution.H @ np.linalg.solve(
            np.eye(len(solution.T)) - solution.params.beta * solution.T, solution.B
        )
        for j, shock in enumerate(SHOCKS):
            output.append(
                {
                    "selection": row["selection"],
                    "kind": row["kind"],
                    "shock": shock,
                    "inflation_impact": float(response[0, 0, j]),
                    "gap_impact": float(response[0, 1, j]),
                    "rate_impact": float(response[0, 2, j]),
                    "gap_minimum": float(response[:, 1, j].min()),
                    "gap_minimum_quarter": int(response[:, 1, j].argmin()),
                    "largest_absolute_rate_quarter": int(abs(response[:, 2, j]).argmax()),
                    "cumulative_gap_pp_quarters": float(100 * total[1, j]),
                    "discounted_cumulative_gap": float(100 * discounted[1, j]),
                    "terminal_price_level_pp": float(100 * total[0, j]),
                }
            )
    return pd.DataFrame(output)


def plot_mechanism(root: Path, frame: pd.DataFrame, paths: pd.DataFrame) -> None:
    """Plot shock-accounting comparisons and impulse timing of joint policies."""
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    joint = "joint_closure" if "joint_closure" in set(frame.selection) else "joint"
    selections = [x for x in ("fixed_rho", "matched_total_age", joint) if x in set(frame.selection)]
    fig, axes = plt.subplots(
        1,
        len(selections),
        figsize=(4.3 * len(selections), 4.3),
        squeeze=False,
        constrained_layout=True,
    )
    palette = ["#a8becb", "#398e9a", "#cc8a50"]
    common_top = float(frame.groupby(["selection", "kind"]).loss.sum().max()) * 1.16
    titles = {
        "fixed_rho": "Common inertia: 0.8",
        "matched_total_age": "Matched information age",
        "joint": "Jointly tuned inertia and feedback",
        "joint_closure": "Joint design: increment-rule limit",
    }
    for ax, label in zip(axes[0], selections):
        table = (
            frame[frame.selection == label]
            .pivot(index="kind", columns="shock", values="loss")
            .reindex(KINDS)
        )
        bottom = np.zeros(3)
        for color, shock in zip(palette, SHOCKS):
            values = table[shock].to_numpy()
            ax.bar(range(3), values, bottom=bottom, color=color, label=shock.replace("_", " "))
            bottom += values
        for j, total in enumerate(bottom):
            ax.text(j, total + 0.15, f"{total:.2f}", ha="center", fontsize=10)
        ax.set_xticks(range(3), ["Current", "Rolling 12", "Geometric"])
        ax.set_title(titles[label])
        ax.set_ylabel("Stabilization loss by source of disturbance")
        ax.set_ylim(0, common_top)
        ax.grid(axis="y", alpha=0.15)
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle(
        "Where the improvement comes from: the same selected policies face every shock", fontsize=13
    )
    for suffix in ("pdf", "png"):
        fig.savefig(root / f"figures/eolie_mechanism_accounting.{suffix}", dpi=180)
    plt.close(fig)

    selection = joint if joint in selections else "fixed_rho"
    data = paths[(paths.selection == selection) & (paths.quarter < 32)]
    fig, axes = plt.subplots(2, 3, figsize=(11.5, 6.4), constrained_layout=True)
    for i, shock in enumerate(("markup", "government_spending")):
        for j, variable in enumerate(("inflation", "gap", "rate")):
            ax = axes[i, j]
            for kind in KINDS:
                values = data[(data.shock == shock) & (data.kind == kind)]
                ax.plot(
                    values.quarter, values[variable], color=COLORS[kind], label=kind.title(), lw=1.8
                )
            ax.axhline(0, color="#999999", lw=0.7)
            ax.set_title(f"{shock.replace('_', ' ').title()}: {variable}")
            ax.set_xlabel("Quarters after one source-SD innovation")
            ax.set_ylabel("Log percentage points" if variable == "gap" else "Annualized log pp")
            ax.grid(alpha=0.15)
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.suptitle(
        f"Policy timing under {'increment' if selection == 'joint_closure' else 'jointly tuned' if selection == 'joint' else 'fixed-inertia'} rules",
        fontsize=14,
    )
    for suffix in ("pdf", "png"):
        fig.savefig(root / f"figures/eolie_mechanism_timing.{suffix}", dpi=180)
    plt.close(fig)


def shock_mix_sensitivity(root: Path) -> list[dict[str, Any]]:
    """Retune the three families under a bounded markup-variance sensitivity.

    The baseline source cap stays fixed. Raw cases vary markup innovation
    variance by 0.5 and 2. A companion composition-only check rescales all
    innovations to retain the source reference rule's rate SD. These are
    designed sensitivities, not estimated uncertainty intervals.
    """
    from .tuning import tune

    cap = moments(solve())["rate_sd"]
    output = []
    for normalization in ("raw_variance", "constant_reference_rate_variance"):
        for multiplier in (0.5, 1.0, 2.0):
            if normalization != "raw_variance" and multiplier == 1:
                continue
            p = replace(Params(), sd_m=Params().sd_m * np.sqrt(multiplier))
            common_scale = 1.0
            if normalization != "raw_variance":
                common_scale = cap / moments(solve(p))["rate_sd"]
                p = replace(
                    p,
                    sd_z=p.sd_z * common_scale,
                    sd_g=p.sd_g * common_scale,
                    sd_m=p.sd_m * common_scale,
                )
            for kind in KINDS:
                row = tune(kind, params=p, cap=cap, rho_max=0.9999)
                compact = {
                    key: value
                    for key, value in row.items()
                    if key not in {"optimizer_outcomes", "global_search"}
                }
                output.append(
                    {
                        "normalization": normalization,
                        "markup_variance_multiplier": multiplier,
                        "common_sd_rescaling": common_scale,
                        **compact,
                    }
                )
    pd.DataFrame(output).to_csv(root / "results/eolie_mechanism_shock_mix.csv", index=False)
    (root / "results/eolie_mechanism_shock_mix.json").write_text(
        json.dumps(output, indent=2) + "\n"
    )
    return output


def audit_floor_condensed(
    row: dict[str, Any], impact: float = 8.0, persistence: float = 0.95, horizon: int = 320
) -> dict[str, Any]:
    """Independently solve a severe floor episode by condensed complementarity.

    This construction eliminates all history states explicitly, retaining
    only x, inflation, and rates each quarter. Policy wedges produce a linear
    map to rate-floor slack. A Fischer--Burmeister solve enforces nonnegative
    wedges and slack with complementary support, independently of the main
    floor solver's regime iteration. The continuation graph is shared as an
    independently verified linear-equilibrium input.
    """
    from .floor import episode_metrics, solve_impact_episode

    p = Params()
    kind, rho, k_pi, k_x = row["kind"], row["rho"], row["k_pi"], row["k_x"]
    s = solve_impact_descriptor(kind, rho, k_pi, k_x)
    co = coefficients(p)
    n = 3 * horizon
    system = np.zeros((n, n))
    rhs = np.zeros(n)
    policy_wedges = np.zeros((n, horizon))
    tail_states = np.zeros((len(s.T), n))
    tail_states[3, 3 * (horizon - 1) + 2] = 1
    if kind == "rolling":
        for j in range(s.policy.window - 1):
            tail_states[4 + j, 3 * (horizon - 1 - j) + 1] = 1
    elif kind == "geometric":
        tail_states[4, 1::3] = (1 - s.policy.decay) * s.policy.decay ** np.arange(horizon)[::-1]
    terminal_jumps = s.F @ tail_states
    demand = -impact / 400 * persistence ** np.arange(horizon)
    for t in range(horizon):
        ix, ip, ii = 3 * t, 3 * t + 1, 3 * t + 2
        system[ix, ix] = co["a"]
        system[ix, ii] = 1
        rhs[ix] = demand[t]
        system[ip, ip] = 1
        system[ip, ix] = -co["kappa"]
        if t + 1 < horizon:
            system[ix, ix + 3] = -co["a"]
            system[ix, ip + 3] = -1
            system[ip, ip + 3] = -p.beta
        else:
            system[ix] -= co["a"] * terminal_jumps[0] + terminal_jumps[1]
            system[ip] -= p.beta * terminal_jumps[1]
        system[ii, ii] = 1
        system[ii, ix] = -k_x
        if t:
            system[ii, ii - 3] = -rho
        if kind == "current":
            system[ii, ip] = -k_pi
        elif kind == "rolling":
            for j in range(min(t + 1, s.policy.window)):
                system[ii, ip - 3 * j] = -k_pi / s.policy.window
        else:
            for j in range(t + 1):
                system[ii, ip - 3 * j] = -k_pi * (1 - s.policy.decay) * s.policy.decay**j
        policy_wedges[ii, t] = 1
    mapping = dense_solve(system, np.column_stack([rhs, policy_wedges]))
    baseline, responses = mapping[:, 0], mapping[:, 1:]
    rate_response = responses[2::3]
    bound = np.log(p.beta)
    baseline_slack = baseline[2::3] - bound

    def complementarity(wedges: np.ndarray) -> np.ndarray:
        slack = baseline_slack + rate_response @ wedges
        return np.hypot(wedges, slack) - wedges - slack

    def jacobian(wedges: np.ndarray) -> np.ndarray:
        slack = baseline_slack + rate_response @ wedges
        length = np.maximum(np.hypot(wedges, slack), 1e-15)
        return np.diag(wedges / length - 1) + (slack / length - 1)[:, None] * rate_response

    opt = least_squares(
        complementarity,
        np.maximum(-baseline_slack, 0),
        jac=jacobian,
        ftol=1e-12,
        xtol=1e-12,
        gtol=1e-12,
        max_nfev=1000,
    )
    condensed = (baseline + responses @ opt.x).reshape(horizon, 3)[:, [1, 0, 2]]
    accepted = solve_impact_episode(
        p, kind, rho, k_pi, k_x, np.zeros(3), horizon=horizon, natural_rate_path=demand
    )
    units = condensed[:80] * SCALES
    score = float((units**2).sum(axis=0) @ np.array([1.0, 1.0, 0.02]))
    return {
        "kind": kind,
        "impact": impact,
        "persistence": persistence,
        "horizon": horizon,
        "independent_success": bool(opt.success),
        "main_status": accepted.status,
        "function_evaluations": opt.nfev,
        "complementarity_residual": float(np.max(abs(complementarity(opt.x)))),
        "minimum_policy_wedge": float(opt.x.min()),
        "minimum_rate_slack": float((condensed[:, 2] - bound).min()),
        "max_path_difference_displayed_units": float(
            np.max(abs(condensed - accepted.outcomes) * SCALES)
        ),
        "independent_floor_quarters_first80": int(np.sum(condensed[:80, 2] <= bound + 1e-9)),
        "independent_first80_loss": score,
        "main_first80_loss": episode_metrics(accepted)["finite_episode_loss"],
        "first80_score_difference": score - episode_metrics(accepted)["finite_episode_loss"],
        "method": "Three-variable condensed history system, exact linear tail, Fischer--Burmeister complementarity; no active-set mask supplied by the main solver.",
    }


def run(root: Path, sensitivity: bool = False) -> dict[str, Any]:
    """Write decomposition tables and endpoint checks for the selected policies."""
    rows = _selected(root)
    cap = moments(solve())["rate_sd"]
    closure = [tune_increment(kind, cap=cap) for kind in KINDS]
    expanded = [tune_increment(kind, cap=cap, bounds=((0.001, 8.0), (0.0, 1.2))) for kind in KINDS]
    endpoint_output = {"selected": closure, "expanded_domain": expanded, "rate_sd_cap": cap}
    (root / "results/eolie_mechanism_closure.json").write_text(
        json.dumps(endpoint_output, indent=2) + "\n"
    )
    rows.extend(closure)
    frame, contrasts, paths = build_accounting(rows)
    frame.to_csv(root / "results/eolie_mechanism_decomposition.csv", index=False)
    contrasts.to_csv(root / "results/eolie_mechanism_contrasts.csv", index=False)
    paths.to_csv(root / "results/eolie_mechanism_irfs.csv", index=False)
    impulse_metrics = impulse_diagnostics(rows)
    impulse_metrics.to_csv(root / "results/eolie_mechanism_impulse_metrics.csv", index=False)
    endpoints = endpoint_audit(rows, cap)
    pd.DataFrame(endpoints).to_csv(root / "results/eolie_mechanism_endpoint.csv", index=False)
    checks = filter_checks()
    result = {
        "selected": rows,
        "rate_sd_cap": cap,
        "checks": checks,
        "contrasts": contrasts.to_dict(orient="records"),
        "increment_limit_audit": endpoints,
        "increment_rule_selection": closure,
        "increment_rule_expanded_domain": expanded,
        "impulse_diagnostics": impulse_metrics.to_dict(orient="records"),
        "accounting": "Same selected policy across all shocks; covariance and quadratic-loss contributions add exactly. Standard deviations do not add.",
        "source_model_sha256": hashlib.sha256(
            (root / "src/eolie/model.py").read_bytes()
        ).hexdigest(),
    }
    (root / "results/eolie_mechanism_summary.json").write_text(json.dumps(result, indent=2) + "\n")
    plot_mechanism(root, frame, paths)
    if sensitivity:
        result["shock_mix_sensitivity"] = shock_mix_sensitivity(root)
        (root / "results/eolie_mechanism_summary.json").write_text(
            json.dumps(result, indent=2) + "\n"
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--sensitivity", action="store_true")
    parser.add_argument("--audit-floor", action="store_true")
    arguments = parser.parse_args()
    if arguments.audit_floor:
        choices = json.loads((arguments.root / "results/eolie_mechanism_closure.json").read_text())[
            "selected"
        ]
        audit = [
            audit_floor_condensed(row, impact=impact) for impact in (6.0, 8.0) for row in choices
        ]
        (arguments.root / "results/eolie_mechanism_floor_review.json").write_text(
            json.dumps(audit, indent=2) + "\n"
        )
        print(json.dumps(audit, indent=2))
    else:
        result = run(arguments.root, sensitivity=arguments.sensitivity)
        print(json.dumps({"checks": result["checks"], "contrasts": result["contrasts"]}, indent=2))
