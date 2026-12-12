"""Predeclared historical comparison of paired nominal-rate floor projections.

This module changes only the projection operator after an origin-only linear
filter. The constrained mean-state, zero-future-innovation path is not a fully
nonlinear conditional expectation. Source policy coefficients remain fixed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from eolie_validation import filtering, indices

from .history import read_observations
from .model import Solution, solve

SEED = 20261205
VARIABLES = ("inflation", "rate")
METHODS = ("linear", "clipped", "floor", "persistence", "mean_forecast")
BASELINES = ("linear", "clipped", "persistence", "mean_forecast")
WINDOWS = (
    ("2008Q4-2015Q4", "2008Q4", "2015Q4", True),
    ("2020Q2-2022Q1", "2020Q2", "2022Q1", True),
    ("2017Q1-2019Q4", "2017Q1", "2019Q4", False),
    ("2022Q3-2026Q3", "2022Q3", "2026Q3", False),
)
Record = dict[str, Any]


def predictions(
    frame: pd.DataFrame,
    solution: Solution,
    *,
    mean_mode: str = "frozen",
    observed_floor: float = 0.0,
    window: int = 80,
    horizon: int = 160,
    check_horizon: int = 320,
    windows: tuple[tuple[str, str, str, bool], ...] = WINDOWS,
    forecaster: Callable[..., Any] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate common-origin projections without using later observations.

    Parameters
    ----------
    frame : pandas.DataFrame
        Complete quarterly index with inflation/rate observations in annualized
        log percentage points. Missing values remain in calendar time.
    solution : Solution
        Original source-policy equilibrium, used for the common linear filter.
    mean_mode : {'frozen', 'rolling'}, optional
        Frozen 1984Q1--2007Q4 means or origin-only trailing-window means.
    observed_floor : float, optional
        Physical bound in observed annualized log percentage points.
    window : int, optional
        Number of calendar quarters used to filter through each origin.
    horizon, check_horizon : int, optional
        Main computational horizon and longer verification horizon for paths
        that bind. The first and fourth projected quarters are scored.
    windows : tuple, optional
        Prespecified target windows: label, inclusive start/end, low-rate flag.
    forecaster : callable or None, optional
        Projection operator injection for information-set tests; None uses
        the verified floor_forecast.forecast_from_origin implementation.

    Returns
    -------
    predictions, diagnostics : pandas.DataFrame
        Paired target rows, including missing outcomes and failed projections,
        plus one solver/initialization record per origin. Baselines remain
        available when the constrained projection fails.

    Raises
    ------
    ValueError
        For missing calendar positions, unsupported centering, insufficient
        frozen training observations, or invalid projection horizons.

    Notes
    -----
    All origins are at or after 2007Q4. A longer-horizon failure or material
    change in either scored endpoint invalidates the primary floor forecast;
    it is not replaced with clipping or the longer solution.
    """
    if not frame.index.equals(pd.period_range(frame.index[0], frame.index[-1], freq="Q")):
        raise ValueError("A complete quarterly index is required")
    if mean_mode not in {"frozen", "rolling"}:
        raise ValueError("mean_mode must be frozen or rolling")
    if horizon < 4 or check_horizon <= horizon:
        raise ValueError("Require main horizon >=4 and a longer check horizon")
    if forecaster is None:
        from .floor_forecast import forecast_from_origin

        forecaster = forecast_from_origin
    train = frame.loc["1984Q1":"2007Q4", list(VARIABLES)].to_numpy(dtype=float)
    if len(train) != 96 or not np.isfinite(train).all():
        raise ValueError("Frozen means require all 96 training observations")
    fixed_mean = np.mean(train, axis=0)
    values = frame[list(VARIABLES)].to_numpy(dtype=float)
    periods = [(label, pd.Period(start), pd.Period(end), low) for label, start, end, low in windows]
    rows: list[Record] = []
    diagnostic_rows: list[Record] = []
    for oi in range(window - 1, len(frame) - 1):
        origin = frame.index[oi]
        if origin < pd.Period("2007Q4"):
            continue
        targets = []
        for ahead in (1, 4):
            ti = oi + ahead
            if ti >= len(frame):
                continue
            target = frame.index[ti]
            for label, start, end, low in periods:
                if start <= target <= end:
                    targets.append((ahead, ti, label, low, start <= origin <= end))
        if not targets:
            continue
        sample = values[oi + 1 - window : oi + 1]
        if np.min(np.isfinite(sample).sum(axis=0)) < int(0.9 * window):
            raise ValueError(f"Insufficient observed filter history at {origin}")
        mean = fixed_mean.copy() if mean_mode == "frozen" else np.nanmean(sample, axis=0)
        history, _ = filtering(solution, sample, mean)
        posterior = history[-1]["state"]
        bundle = forecaster(
            solution,
            posterior,
            mean,
            float(values[oi, 1]),
            observed_floor=observed_floor,
            horizon=horizon,
        )
        floor_path = bundle.floor.copy()
        binding = np.asarray(bundle.constrained.binding, dtype=bool)
        status = str(bundle.status)
        longer_status = "not_needed"
        endpoint_difference = 0.0
        if binding.any() or status != "converged":
            longer = forecaster(
                solution,
                posterior,
                mean,
                float(values[oi, 1]),
                observed_floor=observed_floor,
                horizon=check_horizon,
            )
            longer_status = str(longer.status)
            if status == "converged" and longer_status == "converged":
                endpoint_difference = float(
                    np.max(abs(bundle.floor[[0, 3]] - longer.floor[[0, 3]]))
                )
                if endpoint_difference > 1e-6:
                    status = "horizon_mismatch"
                    floor_path[:] = np.nan
            elif status == "converged":
                status = "long_horizon_" + longer_status
                floor_path[:] = np.nan
            else:
                endpoint_difference = float("nan")
        observed_rate = float(values[oi, 1])
        common = {
            "origin": str(origin),
            "mean_mode": mean_mode,
            "observed_floor": observed_floor,
            "window_start": str(frame.index[oi + 1 - window]),
            "window_end": str(origin),
            "window_quarters": window,
            "inflation_offset": float(mean[0]),
            "rate_offset": float(mean[1]),
            "observed_origin_rate": observed_rate,
            "solver_status": status,
            "main_solver_status": str(bundle.status),
            "long_horizon_status": longer_status,
            "horizon_endpoint_difference_pp": endpoint_difference,
            "binding_h1": bool(binding[0]),
            "binding_within4": bool(binding[:4].any()),
            "binding_any": bool(binding.any()),
            "binding_quarters": int(binding.sum()),
            "inflation_change_h1": float(floor_path[0, 0] - bundle.linear[0, 0]),
            "inflation_change_h4": float(floor_path[3, 0] - bundle.linear[3, 0]),
            "rate_change_h1": float(floor_path[0, 1] - bundle.linear[0, 1]),
            "rate_change_h4": float(floor_path[3, 1] - bundle.linear[3, 1]),
        }
        diagnostic_rows.append(
            {
                **common,
                **bundle.diagnostics,
                **{f"equilibrium_{k}": v for k, v in bundle.constrained.diagnostics.items()},
            }
        )
        for ahead, ti, label, low, origin_in_window in targets:
            for j, variable in enumerate(VARIABLES):
                available = np.flatnonzero(np.isfinite(sample[:, j]))
                latest = int(available[-1])
                rows.append(
                    {
                        **common,
                        "target": str(frame.index[ti]),
                        "horizon": ahead,
                        "period": label,
                        "low_rate_episode": low,
                        "origin_in_target_window": origin_in_window,
                        "variable": variable,
                        "observed": float(values[ti, j]),
                        "linear": float(bundle.linear[ahead - 1, j]),
                        "clipped": float(bundle.clipped[ahead - 1, j]),
                        "floor": float(floor_path[ahead - 1, j]),
                        "persistence": float(sample[latest, j]),
                        "persistence_age": window - 1 - latest,
                        "mean_forecast": float(mean[j]),
                    }
                )
    return pd.DataFrame(rows), pd.DataFrame(diagnostic_rows)


def scores(predicted: pd.DataFrame, draws: int = 2000, seed: int = SEED, *,
           rng: np.random.Generator | None = None) -> pd.DataFrame:
    """Compute paired scores and episode-stratified calendar-block uncertainty.

    Parameters
    ----------
    predicted : pandas.DataFrame
        Common-origin projection rows from predictions(), retaining missing
        outcomes and explicit solver failures.
    draws : int, optional
        Paired bootstrap replicates for each block length, set to 2,000 in the
        locked protocol.
    seed : int, optional
        Deterministic bootstrap seed.

    Returns
    -------
    pandas.DataFrame
        RMSE/MAE/bias for each method on complete-case paired targets, full
        baseline scores and counts, floor-minus-baseline MSE differences and
        descriptive 95% intervals for blocks of two and four quarters. Pooled
        low-rate intervals resample each episode independently.

    Notes
    -----
    A target with a failed floor projection is excluded only from paired
    comparisons; the baseline's full-sample score remains reported. Missing
    targets stay at their calendar positions inside bootstrap blocks.
    """
    if rng is None:
        rng = np.random.default_rng(seed)
    result = []
    for group_key, base in predicted.groupby(
        ["mean_mode", "observed_floor", "variable", "horizon"], sort=True
    ):
        assert isinstance(group_key, tuple)
        mean_mode, bound, variable, horizon = group_key
        groups = [(period, group) for period, group in base.groupby("period", sort=True)]
        low = base[base.low_rate_episode]
        if len(low):
            groups.append(("pooled_low_rate", low))
        for period, group in groups:
            segments = []
            for _, episode in group.groupby("period", sort=True):
                indexed = episode.set_index("target")
                calendar = pd.period_range(
                    indexed.index.min(), indexed.index.max(), freq="Q"
                ).astype(str)
                indexed = indexed.reindex(calendar)
                error = np.column_stack(
                    [(indexed[m] - indexed.observed).to_numpy(dtype=float) for m in METHODS]
                )
                complete = np.isfinite(error).all(axis=1)
                error[~complete] = np.nan
                segments.append(error)
            paired = np.vstack(segments)
            complete = np.isfinite(paired).all(axis=1)
            observed = np.isfinite(group.observed.to_numpy(dtype=float))
            row: Record = {
                "mean_mode": mean_mode,
                "observed_floor": float(bound),
                "period": period,
                "variable": variable,
                "horizon": int(horizon),
                "calendar_quarters": len(paired),
                "n_observed": int(observed.sum()),
                "n_paired": int(complete.sum()),
                "failed_floor_targets": int((observed & ~np.isfinite(group.floor)).sum()),
                "binding_h1_frequency": float(group.binding_h1.mean()),
                "binding_within4_frequency": float(group.binding_within4.mean()),
                "binding_any_frequency": float(group.binding_any.mean()),
                "mean_abs_floor_inflation_change": float(
                    np.nanmean(abs(group[f"inflation_change_h{horizon}"]))
                ),
                "max_abs_floor_inflation_change": float(
                    np.nanmax(abs(group[f"inflation_change_h{horizon}"]))
                ),
                "max_abs_floor_rate_change": float(
                    np.nanmax(abs(group[f"rate_change_h{horizon}"]))
                ),
            }
            for j, method in enumerate(METHODS):
                err = paired[complete, j]
                full = (group[method] - group.observed).to_numpy(dtype=float)
                full = full[np.isfinite(full)]
                row[f"{method}_n_full"] = len(full)
                for suffix, values in [("", err), ("_full", full)]:
                    row[f"{method}{suffix}_rmse"] = (
                        float(np.sqrt(np.mean(values**2))) if len(values) else np.nan
                    )
                    row[f"{method}{suffix}_mae"] = (
                        float(np.mean(abs(values))) if len(values) else np.nan
                    )
                    row[f"{method}{suffix}_bias"] = (
                        float(np.mean(values)) if len(values) else np.nan
                    )
            fj = METHODS.index("floor")
            differences = (
                paired[:, fj, None] ** 2 - paired[:, [METHODS.index(m) for m in BASELINES]] ** 2
            )
            for j, baseline in enumerate(BASELINES):
                row[f"mse_difference_vs_{baseline}"] = (
                    float(np.nanmean(differences[:, j])) if complete.any() else np.nan
                )
            for block in (4, 2):
                estimates = []
                for _ in range(draws):
                    sample = np.vstack(
                        [segment[indices(len(segment), block, rng)] for segment in segments]
                    )
                    valid = np.isfinite(sample).all(axis=1)
                    if valid.any():
                        chosen = sample[valid]
                        estimates.append(
                            np.mean(
                                chosen[:, fj, None] ** 2
                                - chosen[:, [METHODS.index(m) for m in BASELINES]] ** 2,
                                axis=0,
                            )
                        )
                intervals = (
                    np.quantile(estimates, [0.025, 0.975], axis=0)
                    if estimates
                    else np.full((2, len(BASELINES)), np.nan)
                )
                for j, baseline in enumerate(BASELINES):
                    row[f"mse_difference_vs_{baseline}_block{block}_lo"] = float(intervals[0, j])
                    row[f"mse_difference_vs_{baseline}_block{block}_hi"] = float(intervals[1, j])
            result.append(row)
    return pd.DataFrame(result)


def make_figures(root: Path, metrics: pd.DataFrame, predicted: pd.DataFrame) -> None:
    """Render all episode-level primary comparisons and activation diagnostics.

    Parameters
    ----------
    root : pathlib.Path
        Output root; only eolie_floor_validation-prefixed figures are written.
    metrics, predicted : pandas.DataFrame
        Complete scores and projection rows from the locked protocol.

    Returns
    -------
    None
        Writes paired PNG/PDF figures for primary scores and projection paths.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    (root / "figures").mkdir(parents=True, exist_ok=True)
    chosen = metrics[(metrics.mean_mode == "frozen") & (metrics.observed_floor == 0)]
    labels = [row[0] for row in WINDOWS]
    colors = {
        "linear": "#34495E",
        "clipped": "#BD8A54",
        "floor": "#168A87",
        "persistence": "#8D698D",
        "mean_forecast": "#A6A6A6",
    }
    titles = {
        "linear": "Linear",
        "clipped": "Rate-clipped linear",
        "floor": "Equilibrium floor",
        "persistence": "Persistence",
        "mean_forecast": "Fixed mean",
    }
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.4), layout="constrained")
    primary = predicted[(predicted.mean_mode == "frozen") & (predicted.observed_floor == 0)]
    origin_flags = primary.groupby("origin").binding_any.first()
    fig.suptitle(
        f"Frozen means, zero rate floor: {int(origin_flags.sum())}/{len(origin_flags)} origins bind; "
        "overlapping model scores are identical",
        fontsize=12,
    )
    for vi, variable in enumerate(VARIABLES):
        for hi, ahead in enumerate((1, 4)):
            ax = axes[vi, hi]
            table = chosen[(chosen.variable == variable) & (chosen.horizon == ahead)].set_index(
                "period"
            )
            for j, method in enumerate(METHODS):
                ax.bar(
                    np.arange(4) + (j - 2) * 0.15,
                    table.loc[labels, method + "_rmse"],
                    0.145,
                    color=colors[method],
                    label=titles[method],
                )
            ax.set_xticks(
                range(4), ["2008Q4–15Q4", "2020Q2–22Q1", "2017–19", "2022Q3–26Q3"], rotation=12
            )
            ax.set_title(
                f"{'Inflation' if variable == 'inflation' else 'Rate'}, {ahead}-quarter endpoint"
            )
            ax.set_ylabel("RMSE (annualized log pp)")
            ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend(frameon=False, fontsize=8, ncol=2)
    fig.savefig(root / "figures/eolie_floor_validation_scores.pdf", bbox_inches="tight")
    fig.savefig(root / "figures/eolie_floor_validation_scores.png", dpi=180, bbox_inches="tight")
    plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), layout="constrained")
    fig.suptitle(
        "Primary low-rate episodes: the inactive floor leaves the linear projection unchanged",
        fontsize=12,
    )
    subset = predicted[
        (predicted.mean_mode == "frozen")
        & (predicted.observed_floor == 0)
        & (predicted.horizon == 1)
    ]
    for vi, variable in enumerate(VARIABLES):
        for ei, episode in enumerate(labels[:2]):
            ax = axes[vi, ei]
            rows = subset[(subset.variable == variable) & (subset.period == episode)].sort_values(
                "target"
            )
            dates = pd.PeriodIndex(rows.target, freq="Q").to_timestamp()
            ax.plot(dates, rows.observed, color="#111111", lw=2, label="Observed")
            identical = np.allclose(rows.linear, rows.floor, atol=1e-10, rtol=0, equal_nan=True)
            identical &= np.allclose(rows.clipped, rows.floor, atol=1e-10, rtol=0, equal_nan=True)
            if identical:
                ax.plot(
                    dates,
                    rows.floor,
                    color=colors["floor"],
                    lw=1.6,
                    label="Model: linear = clipped = equilibrium floor",
                )
            else:
                for method in ("linear", "floor", "clipped"):
                    ax.plot(
                        dates,
                        rows[method],
                        color=colors[method],
                        lw=1.4,
                        ls=":" if method == "clipped" else "-",
                        label=titles[method],
                    )
            ax.set_title(f"{episode}: {variable}")
            ax.set_ylabel("Annualized log pp")
            ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend(frameon=False, fontsize=8)
    fig.savefig(root / "figures/eolie_floor_validation_paths.pdf", bbox_inches="tight")
    fig.savefig(root / "figures/eolie_floor_validation_paths.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def run(root: Path, draws: int = 2000) -> Record:
    """Execute the prespecified experiment only after its protocol exists.

    Parameters
    ----------
    root : pathlib.Path
        Project root containing the frozen observations and protocol document.
    draws : int, optional
        Number of paired bootstrap draws; the final protocol requires 2,000.

    Returns
    -------
    dict
        Complete result metadata, score records, hashes, failure/activation
        counts, and runtime. All scientific artifacts use a new filename prefix.
    """
    started = time.perf_counter()
    root = Path(root)
    protocol = root / "docs/eolie_floor_validation_protocol.md"
    if not protocol.exists():
        raise FileNotFoundError(
            "The prespecified floor-validation protocol must exist before scoring"
        )
    (root / "results").mkdir(parents=True, exist_ok=True)
    frame = read_observations(root)
    solution = solve()
    pieces, diags = [], []
    for mean_mode in ("frozen", "rolling"):
        for bound in (0.0, 0.125):
            pred, diag = predictions(frame, solution, mean_mode=mean_mode, observed_floor=bound)
            pieces.append(pred)
            diags.append(diag)
            print(
                mean_mode,
                bound,
                "origins",
                len(diag),
                "binding",
                int(diag.binding_any.sum()),
                "failures",
                int((diag.solver_status != "converged").sum()),
                flush=True,
            )
    predicted = pd.concat(pieces, ignore_index=True)
    diagnostics = pd.concat(diags, ignore_index=True)
    predicted.to_csv(root / "results/eolie_floor_validation_predictions.csv", index=False)
    diagnostics.to_csv(root / "results/eolie_floor_validation_diagnostics.csv", index=False)
    diagnostics[diagnostics.solver_status != "converged"].to_csv(
        root / "results/eolie_floor_validation_failures.csv", index=False
    )
    metrics = scores(predicted, draws=draws)
    metrics.to_csv(root / "results/eolie_floor_validation_metrics.csv", index=False)
    make_figures(root, metrics, predicted)
    sources = [
        "docs/eolie_floor_validation_protocol.md",
        "src/eolie/model.py",
        "src/eolie/floor.py",
        "src/eolie/floor_forecast.py",
        "src/eolie/floor_validation.py",
        "results/eolie_validation_observations.csv",
        "data/eolie_validation/CPIAUCSL.csv",
        "data/eolie_validation/FEDFUNDS.csv",
    ]
    metric_json = metrics.to_json(orient="records")
    assert metric_json is not None
    summary = {
        "protocol": str(protocol.relative_to(root)),
        "seed": SEED,
        "bootstrap_draws": draws,
        "computational_horizon": 160,
        "verification_horizon": 320,
        "scope": "Mean-state zero-future-innovation projections from the same one-sided linear filter; not a constrained nonlinear conditional mean or causal policy experiment.",
        "methods": list(METHODS),
        "windows": WINDOWS,
        "origin_records": len(diagnostics),
        "failed_origins": int((diagnostics.solver_status != "converged").sum()),
        "binding_origins": int(diagnostics.binding_any.sum()),
        "max_horizon_endpoint_difference_pp": float(
            diagnostics.horizon_endpoint_difference_pp.max()
        ),
        "metrics": json.loads(metric_json),
        "sha256": {
            name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in sources
        },
        "seconds": time.perf_counter() - started,
    }
    (root / "results/eolie_floor_validation_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    run(args.root)
