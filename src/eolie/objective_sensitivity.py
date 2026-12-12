"""Separate objective weights, policy retuning, and cumulative recession costs.

All policies face the same rate-level SD cap and private economy. The
stationary score uses the full published independent shock mixture. Markup
impulse scores are a separate conditional experiment and are labeled as such.
"""

from __future__ import annotations

import argparse
import json
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.linalg import solve_discrete_lyapunov
from scipy.optimize import NonlinearConstraint, differential_evolution, minimize

from .memory_design import _dump, evaluate_design, plain_record, solve_record
from .model import Params, Solution, impulse_responses
from .tuning import RATE_CAP

BASE_WEIGHTS = (1.0, 0.02)
OUTPUT_WEIGHTS = (0.25, 0.5, 1.0, 2.0, 4.0)
RATE_WEIGHTS = (0.0, 0.02, 0.1)
SOURCE_EXTRA_WEIGHTS = ((1.0, 0.04), (0.048, 0.0), (0.048, 0.077), (0.048, 0.154))
SLACK_CAP_WEIGHTS = ((1.0, 0.25),)
MAX_AGE = 12.0
MAX_WINDOW = 25
PALETTE = {"current": "#2b3d4f", "rolling": "#d47c42", "geometric": "#14838a"}
LABELS = {"current": "Current inflation", "rolling": "Rolling memory", "geometric": "Fading memory"}


def weighted_score(variances: np.ndarray, output_weight: float, rate_weight: float) -> float:
    """Score displayed-unit variances/energies, rejecting negative weights."""
    if not np.isfinite(output_weight + rate_weight) or min(output_weight, rate_weight) < 0:
        raise ValueError("Weights must be finite and nonnegative")
    return float(np.asarray(variances) @ [1.0, output_weight, rate_weight])


def variance_components(row: dict[str, Any]) -> np.ndarray:
    """Return stationary variances in annualized-rate and output-percent units."""
    return np.square([row["inflation_sd"], row["output_gap_sd"], row["rate_sd"]])


def reversal_threshold(a: np.ndarray, b: np.ndarray, rate_weight: float) -> dict[str, Any]:
    """Solve J_a-J_b=0 as an affine function of the output-variance weight.

    A positive finite threshold changes the preferred fixed policy. Tiny
    rate differences are suppressed only when below the declared numerical
    tolerance, avoiding a spurious reversal at enormous weights from roundoff.
    """
    delta = np.asarray(a) - np.asarray(b)
    delta[np.abs(delta) < 1e-7] = 0.0
    intercept = float(delta[0] + rate_weight * delta[2])
    slope = float(delta[1])
    threshold = -intercept / slope if slope else None
    return {"difference_at_zero_output_weight": intercept, "difference_slope": slope,
            "positive_crossing": float(threshold) if threshold is not None and threshold > 0 else None,
            "preferred_below": "a" if intercept < 0 else "b",
            "rate_weight": rate_weight, "variance_tolerance": 1e-7}


def impulse_summary(solution: Solution, *, shock: int = 2,
                    negative_area_tolerance: float = 1e-8) -> dict[str, Any]:
    """Calculate exact signed totals/energies and tightly bounded negative area.

    The Lyapunov energy matrix supplies a bound on the absolute remaining
    output-path sum. Duration counts economically visible negative quarters
    (gap below -0.01 percent), since an asymptotic decay need not hit zero.
    """
    s = solution
    size = len(s.T)
    b = s.B[:, shock]
    cumulative = s.H @ np.linalg.solve(np.eye(size) - s.T, b)
    shock_cov = solve_discrete_lyapunov(s.T, np.outer(b, b))
    energies = np.diag(s.H @ shock_cov @ s.H.T) * np.square([400.0, 100.0, 400.0])
    p = solve_discrete_lyapunov(s.T.T, np.eye(size))
    p = (p + p.T) / 2
    q = float(np.sqrt(max(0.0, 1.0 - 1.0 / np.linalg.eigvalsh(p)[-1])))
    dual_norm = float(np.sqrt(max(0.0, s.H[1] @ np.linalg.solve(p, s.H[1]))))
    horizon = 128
    while True:
        tail_state = np.linalg.matrix_power(s.T, horizon) @ b
        energy_norm = float(np.sqrt(max(0.0, tail_state @ p @ tail_state)))
        tail_bound = 100 * dual_norm * energy_norm / (1 - q)
        if tail_bound < negative_area_tolerance:
            break
        horizon *= 2
        if horizon > 16384:
            raise ValueError("Unable to bound the cumulative negative-gap tail")
    path = impulse_responses(s, horizon)[:, :, shock] * [400.0, 100.0, 400.0]
    gap = path[:, 1]
    visible = np.flatnonzero(gap < -0.01)
    return {
        "markup_inflation_energy": float(energies[0]),
        "markup_output_energy": float(energies[1]),
        "markup_rate_energy": float(energies[2]),
        "markup_baseline_episode_score": weighted_score(energies, *BASE_WEIGHTS),
        "cumulative_signed_gap_pp_quarters": float(100 * cumulative[1]),
        "cumulative_negative_gap_pp_quarters": float(-np.minimum(gap, 0).sum()),
        "cumulative_positive_gap_pp_quarters": float(np.maximum(gap, 0).sum()),
        "negative_area_tail_bound": tail_bound,
        "negative_area_horizon": horizon,
        "peak_output_contraction_percent": float(-gap.min()),
        "peak_contraction_quarter": int(gap.argmin()),
        "negative_quarters_below_001_percent": int(len(visible)),
        "last_negative_quarter_below_001_percent": int(visible[-1]) if len(visible) else None,
        "terminal_price_level_percent": float(100 * cumulative[0]),
        "signed_total_truncation_error": float(abs(gap.sum() - 100 * cumulative[1])),
        "energy_path_error": float(np.max(abs(np.square(path).sum(axis=0) - energies))),
    }


def tune_weighted(kind: str, output_weight: float, rate_weight: float, *,
                  window: int = 1, starts: list[dict[str, Any]] | None = None,
                  gain_bounds: tuple[tuple[float, float], tuple[float, float]] = ((0.0001, 8), (0, 1.2)),
                  global_check: bool = False, params: Params = Params(),
                  cap: float = RATE_CAP) -> dict[str, Any]:
    """Retune inertia and both gains, with freely selected fading decay."""
    weighted_score(np.ones(3), output_weight, rate_weight)
    free_decay = kind == "geometric"
    solver_kind = "accumulator" if free_decay else kind
    bounds = [(0.0, 1.0), *gain_bounds] + ([(0.0, MAX_AGE / (1 + MAX_AGE))] if free_decay else [])

    @lru_cache(maxsize=30000)
    def calc(v: tuple[float, ...]) -> dict[str, Any] | None:
        try:
            row = evaluate_design(solver_kind, *v[:3], params=params, cap=cap,
                                  window=window, decay=v[3] if free_decay else 0)
            row["source_weight_score"] = row["loss"]
            row["loss"] = weighted_score(variance_components(row), output_weight, rate_weight)
            return row
        except (ValueError, np.linalg.LinAlgError):
            return None

    def objective(v: np.ndarray) -> float:
        row = calc(tuple(float(x) for x in v))
        return row["loss"] if row is not None else 1e8

    def slack(v: np.ndarray) -> float:
        row = calc(tuple(float(x) for x in v))
        return cap - row["rate_sd"] if row is not None else -1e4

    grid = []
    for rho in (0.0, 0.5, 0.85, 1.0):
        for kpi in (0.1, 0.35, 0.8, 1.8, 4.0):
            for kx in (0.025, 0.1, 0.25):
                for decay in ((0.0, 0.5, MAX_AGE / (1 + MAX_AGE)) if free_decay else (0.0,)):
                    v = np.array([rho, kpi, kx] + ([decay] if free_decay else []))
                    if slack(v) >= -2e-7:
                        grid.append((objective(v), v))
    grid.sort(key=lambda item: item[0])
    seeds = [v for _, v in grid[:4]]
    for rho in (0.0, 0.5, 0.85, 1.0):
        same_rho = [v for _, v in grid if abs(v[0] - rho) < 1e-10]
        if same_rho:
            seeds.append(same_rho[0])
    for row in starts or []:
        gain = row["k_pi"]
        decay = row.get("decay", 0)
        if free_decay and row["kind"] == "geometric":
            gain *= 1 - decay
        if free_decay and row["kind"] not in ("geometric", "accumulator"):
            decay = 0.0  # Explicit current-policy nesting candidate.
        seeds.append(np.array([row["rho"], gain, row["k_x"]] + ([decay] if free_decay else [])))
    if not seeds:
        seeds = [np.array([1.0, 0.6, 0.1] + ([0.5] if free_decay else []))]
    seeds = list({tuple(v): v for v in seeds}.values())
    outcomes: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []

    def local(v: np.ndarray, origin: str) -> None:
        x0 = np.array([np.clip(x, *bound) for x, bound in zip(v, bounds)])
        seed_row = calc(tuple(float(x) for x in x0))
        if seed_row is not None and seed_row["feasible"]:
            # Retaining a feasible starting policy enforces family nesting.
            candidates.append(seed_row)
        opt = minimize(objective, x0, method="SLSQP", bounds=bounds,
                       constraints=[{"type": "ineq", "fun": slack}],
                       options={"ftol": 3e-10, "maxiter": 250})
        row = calc(tuple(float(x) for x in opt.x))
        feasible = row is not None and row["feasible"]
        outcomes.append({"origin": origin, "start": x0.tolist(), "point": opt.x.tolist(),
                         "success": bool(opt.success), "feasible": bool(feasible),
                         "loss": None if row is None else row["loss"],
                         "message": str(opt.message), "iterations": int(opt.nit)})
        if feasible and opt.success:
            candidates.append(row)

    for v in seeds:
        local(v, "multistart")
    global_record = None
    if global_check:
        de = differential_evolution(objective, bounds,
                                    constraints=NonlinearConstraint(slack, 0, np.inf),
                                    popsize=10, maxiter=100, tol=1e-6, atol=1e-8,
                                    rng=np.random.default_rng(20261203), polish=False)
        global_record = {"success": bool(de.success), "message": str(de.message),
                         "point": de.x.tolist(), "loss": float(de.fun)}
        local(de.x, "global_polish")
    if not candidates:
        raise ValueError(f"No feasible policy for {kind}, weights {(output_weight, rate_weight)}")
    best = dict(min(candidates, key=lambda row: row["loss"]))
    best["optimizer_gain"] = best["k_pi"]
    best["gain_upper_hit"] = any(abs(best[key] - bound[1]) < 1e-5
                                 for key, bound in zip(("k_pi", "k_x"), gain_bounds))
    if free_decay:
        best["kind"] = "geometric"
        best["immediate_inflation_gain"] = best["k_pi"]
        best["k_pi"] /= 1 - best["decay"]
        best["phi_pi"] = best["k_pi"] / (1 - best["rho"]) if best["rho"] < 1 else None
        best["gain_parameterization"] = "normalized_average"
    best.update(output_weight=output_weight, rate_weight=rate_weight,
                optimizer_outcomes=outcomes, global_search=global_record,
                bounds=[list(x) for x in bounds], grid_feasible_count=len(grid))
    return best


def tune_families(output_weight: float, rate_weight: float,
                  warm: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Enumerate every admissible rolling length and expand any active gain bound."""
    gains = ((0.0001, 8.0), (0.0, 1.2))
    for expansion in range(5):
        current = tune_weighted("current", output_weight, rate_weight, starts=warm,
                                gain_bounds=gains, global_check=True)
        profile = []
        previous = current
        for window in range(1, MAX_WINDOW + 1):
            row = tune_weighted("rolling", output_weight, rate_weight, window=window,
                                starts=[current, previous, *warm], gain_bounds=gains)
            profile.append(row)
            previous = row
        rolling = min(profile, key=lambda row: row["loss"])
        rolling = tune_weighted("rolling", output_weight, rate_weight, window=rolling["window"],
                                starts=[rolling], gain_bounds=gains, global_check=True)
        fading = tune_weighted("geometric", output_weight, rate_weight,
                               starts=[current, *warm], gain_bounds=gains, global_check=True)
        selected = [current, rolling, fading]
        if any(row["gain_upper_hit"] for row in [*profile, *selected]):
            gains = tuple((a, 2 * b) for a, b in gains)
            continue
        for row in selected:
            row["gain_domain_expansions"] = expansion
            row["gain_percent"] = 100 * (1 - row["loss"] / current["loss"])
            row.update(impulse_summary(solve_record(row)))
            row["markup_own_weight_episode_score"] = weighted_score(
                np.array([row["markup_inflation_energy"], row["markup_output_energy"], row["markup_rate_energy"]]),
                output_weight, rate_weight)
        return selected, profile
    raise ValueError("Gain domain remains binding after four expansions")


def make_figure(root: Path, selected: pd.DataFrame, fixed: pd.DataFrame) -> None:
    """Display objective robustness and the distinct shortfall trade-off."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import NullLocator

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7), constrained_layout=True)
    for rate, marker in zip(RATE_WEIGHTS, ("o", "s", "^")):
        subset = selected[(selected.kind == "geometric") & np.isclose(selected.rate_weight, rate)
                          & selected.output_weight.isin(OUTPUT_WEIGHTS)].sort_values("output_weight")
        axes[0, 0].plot(subset.output_weight, subset.gain_percent, marker=marker,
                        label=fr"Rate weight $\lambda_i={rate:g}$")
    axes[0, 0].set(xscale="log", xlabel=r"Output-variance weight $\lambda_x$",
                   ylabel="Retuned fading gain over current (%)",
                   title="A. Stationary objective: full shock mixture")
    axes[0, 0].legend(fontsize=8)
    for kind in LABELS:
        q = selected[np.isclose(selected.rate_weight, 0.02) & (selected.kind == kind)
                     & selected.output_weight.isin(OUTPUT_WEIGHTS)].sort_values("output_weight")
        axes[0, 1].plot(q.output_weight, q.cumulative_negative_gap_pp_quarters,
                        "o-", color=PALETTE[kind], label=LABELS[kind])
    axes[0, 1].set(xscale="log", xlabel=r"Output-variance weight $\lambda_x$",
                   ylabel="Cumulative output shortfall (%-quarters)",
                   title=r"B. Retuned rules, same markup shock ($\lambda_i=.02$)")
    axes[0, 1].legend(fontsize=8)
    for ax in axes[0]:
        ax.set_xticks(OUTPUT_WEIGHTS, [".25", ".5", "1", "2", "4"])
        ax.xaxis.set_minor_locator(NullLocator())
    base = fixed[np.isclose(fixed.output_weight, 1) & np.isclose(fixed.rate_weight, .02)]
    x = np.arange(3)
    for j, kind in enumerate(LABELS):
        row = base[base.kind == kind].iloc[0]
        axes[1, 0].bar(j - .16, -row.cumulative_signed_gap_pp_quarters, width=.3,
                       color=PALETTE[kind], alpha=.45)
        axes[1, 0].bar(j + .16, row.cumulative_negative_gap_pp_quarters, width=.3,
                       color=PALETTE[kind])
    axes[1, 0].set(xticks=x, xticklabels=["Current", "Rolling", "Fading"],
                   ylabel="Output-gap area (%-quarters)",
                   title="C. Fixed reference policies: net vs. negative area")
    axes[1, 0].text(.03, .96, "Light: net shortfall\nDark: all below-zero quarters",
                    transform=axes[1, 0].transAxes, va="top", fontsize=8)
    wx = np.linspace(0, 8, 81)
    episode_scores = {}
    energies = {}
    for kind in ("rolling", "geometric"):
        row = base[base.kind == kind].iloc[0]
        energy = np.array([row.markup_inflation_energy, row.markup_output_energy, row.markup_rate_energy])
        energies[kind] = energy
        episode_scores[kind] = np.array([weighted_score(energy, w, .02) for w in wx])
    axes[1, 1].plot(wx, episode_scores["geometric"] - episode_scores["rolling"], color=PALETTE["geometric"])
    crossing = reversal_threshold(energies["geometric"], energies["rolling"], .02)["positive_crossing"]
    axes[1, 1].axhline(0, color="gray", lw=.8)
    if crossing is not None:
        axes[1, 1].axvline(crossing, color="gray", ls=":", lw=.8)
        axes[1, 1].annotate(f"Ranking reverses at {crossing:.2f}", xy=(crossing, 0),
                            xytext=(1.0, .10), arrowprops={"arrowstyle": "->", "color": "gray"}, fontsize=9)
    axes[1, 1].text(.04, .05, "Fading has lower loss", transform=axes[1, 1].transAxes, fontsize=9)
    axes[1, 1].text(.65, .95, "Rolling has lower loss", transform=axes[1, 1].transAxes, va="top", fontsize=9)
    axes[1, 1].set(xlabel=r"Output-variance weight $\lambda_x$",
                   ylabel="Markup episode loss: fading minus rolling",
                   title="D. A conditional reversal with fixed policies")
    for suffix in ("pdf", "png"):
        fig.savefig(root / f"figures/eolie_objective_sensitivity.{suffix}", dpi=180)
    plt.close(fig)


def run(root: Path, *, resume: bool = False) -> dict[str, Any]:
    """Run the predeclared preference grid and preserve all candidate profiles."""
    start = time.perf_counter()
    central = json.loads((root / "results/eolie_memory_design_selected.json").read_text())["practical_selected"]
    weights = ([(x, i) for x in OUTPUT_WEIGHTS for i in RATE_WEIGHTS]
               + list(SOURCE_EXTRA_WEIGHTS) + list(SLACK_CAP_WEIGHTS))
    fixed = []
    for row in central:
        metrics = impulse_summary(solve_record(row))
        for output_weight, rate_weight in weights:
            fixed.append({**plain_record(row), **metrics, "output_weight": output_weight,
                          "rate_weight": rate_weight,
                          "loss": weighted_score(variance_components(row), output_weight, rate_weight)})
    fixed_frame = pd.DataFrame(fixed)
    for output_weight, rate_weight in weights:
        mask = np.isclose(fixed_frame.output_weight, output_weight) & np.isclose(fixed_frame.rate_weight, rate_weight)
        ref = float(fixed_frame[mask & (fixed_frame.kind == "current")].loss.iloc[0])
        fixed_frame.loc[mask, "gain_percent"] = 100 * (1 - fixed_frame.loc[mask, "loss"] / ref)
    fixed_frame.to_csv(root / "results/eolie_objective_fixed.csv", index=False)
    rows, profiles, histories = [], [], []
    existing_path = root / "results/eolie_objective_optimizer.json"
    cached = {tuple(item["weights"]): item for item in json.loads(existing_path.read_text())} if resume and existing_path.exists() else {}
    warm = central
    for output_weight, rate_weight in weights:
        old = cached.get((output_weight, rate_weight))
        if old is None:
            selected, profile = tune_families(output_weight, rate_weight, warm)
        else:
            selected, profile = old["selected"], old["rolling_profile"]
        rows.extend(plain_record(x) for x in selected)
        profiles.extend(plain_record(x) for x in profile)
        histories.append({"weights": [output_weight, rate_weight], "selected": selected,
                          "rolling_profile": profile})
        warm = selected
        print("WEIGHTS", output_weight, rate_weight,
              [(r["kind"], r["window"], r["decay"], r["loss"]) for r in selected], flush=True)
        _dump(root / "results/eolie_objective_optimizer.json", histories)
        pd.DataFrame(rows).to_csv(root / "results/eolie_objective_retuned.csv", index=False)
    frame = pd.DataFrame(rows)
    pd.DataFrame(profiles).to_csv(root / "results/eolie_objective_rolling_profiles.csv", index=False)
    base = fixed_frame[np.isclose(fixed_frame.output_weight, 1) & np.isclose(fixed_frame.rate_weight, .02)]
    comparisons = []
    for domain, columns in [("stationary_full_shock_mixture", ["inflation_sd", "output_gap_sd", "rate_sd"]),
                            ("conditional_markup_episode", ["markup_inflation_energy", "markup_output_energy", "markup_rate_energy"])]:
        for a, b in (("geometric", "current"), ("geometric", "rolling"), ("rolling", "current")):
            va = base[base.kind == a][columns].iloc[0].to_numpy(float)
            vb = base[base.kind == b][columns].iloc[0].to_numpy(float)
            if domain.startswith("stationary"):
                va, vb = va**2, vb**2
            comparisons.append({"domain": domain, "policy_a": a, "policy_b": b,
                                "a_components": va.tolist(), "b_components": vb.tolist(),
                                **reversal_threshold(va, vb, .02)})
    pivot = frame.pivot(index=["output_weight", "rate_weight"], columns="kind", values="loss")
    winners = [{"output_weight": float(row.output_weight), "rate_weight": float(row.rate_weight),
                "winner": row[["current", "rolling", "geometric"]].idxmin(),
                "fading_minus_rolling": float(row["geometric"]-row["rolling"])}
               for _, row in pivot.reset_index().iterrows()]
    summary = {"weights": weights, "reference_rate_cap": RATE_CAP, "max_mean_age": MAX_AGE,
               "rolling_windows": [1, MAX_WINDOW], "selected_policy_count": len(rows),
               "rolling_profile_count": len(profiles),
               "fading_gain_percent_range": [float(frame[frame.kind == "geometric"].gain_percent.min()),
                                             float(frame[frame.kind == "geometric"].gain_percent.max())],
               "all_selected_inertia_one": bool(np.allclose(frame.rho, 1, atol=1e-8)),
               "winners": winners, "fixed_policy_crossings": comparisons,
               "max_negative_area_tail_bound": float(frame.negative_area_tail_bound.max()),
               "max_equilibrium_residual": float(frame.equilibrium_residual.max()),
               "max_constraint_residual": float(frame.constraint_residual.max()),
               "maximum_gain_domain_expansions": int(frame.gain_domain_expansions.max()),
               "elapsed_seconds": time.perf_counter()-start,
               "scope": "Normative weight sensitivity; no estimated preferences or consumption-equivalent welfare. Retuned stationary scores use all source shocks; markup cumulative metrics and conditional crossings use one source-SD markup innovation."}
    _dump(root / "results/eolie_objective_summary.json", summary)
    make_figure(root, frame, fixed_frame)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--resume", action="store_true", help="Reuse this module's partial optimizer records")
    args = parser.parse_args()
    run(args.root.resolve(), resume=args.resume)
