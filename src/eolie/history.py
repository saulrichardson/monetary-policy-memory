"""Chronological historical-period diagnostics with a frozen forecasting protocol.

Structural dynamics remain at source calibration. Trailing-window observation
means adapt using only information available at each forecast origin. Early
periods are retrospective diagnostics because the literature calibration was
informed by historical data. All observations are current-vintage snapshots.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from eolie_validation import filtering, indices

from .model import Solution, solve

PERIODS = (
    ("1975–83", "1975Q1", "1983Q4"),
    ("1984–99", "1984Q1", "1999Q4"),
    ("2000–07", "2000Q1", "2007Q4"),
    ("2008–15", "2008Q1", "2015Q4"),
    ("2016–19", "2016Q1", "2019Q4"),
    ("2020–22Q2", "2020Q1", "2022Q2"),
    ("2022Q3–26", "2022Q3", "2026Q3"),
)
SEED = 20261204
VARIABLES = ("inflation", "rate")


def read_observations(root: Path) -> pd.DataFrame:
    """Read the previously transformed data without changing any source file."""
    frame = pd.read_csv(root / "results/eolie_validation_observations.csv")
    frame.index = pd.PeriodIndex(frame.pop("quarter"), freq="Q")
    return frame


def predictions(
    frame: pd.DataFrame,
    solution: Solution,
    window: int = 80,
    first_target: str = "1975Q1",
    last_target: str = "2026Q3",
) -> pd.DataFrame:
    """Forecast endpoints using trailing-window means and origin-only data.

    Parameters
    ----------
    frame : pandas.DataFrame
        Quarterly inflation and rate observables with missing values retained.
    solution : Solution
        Fixed source equilibrium. It is not the counterfactual optimized rule.
    window : int
        Number of calendar quarters in each fitting/filter window.
    first_target, last_target : str
        Inclusive target-date bounds. Warmup availability can shorten horizons.

    Returns
    -------
    pandas.DataFrame
        One paired row per origin, target, horizon and variable. Model and both
        baselines share exactly the same observed targets. A fixed-mean model
        is included only for origins after its original training period.
    """
    if not frame.index.equals(pd.period_range(frame.index[0], frame.index[-1], freq="Q")):
        raise ValueError("A complete quarterly index is required")
    data = frame[list(VARIABLES)].to_numpy(dtype=float)
    loading = 400.0 * solution.H[[0, 2]]
    frozen_sample = frame.loc["1984Q1":"2007Q4", list(VARIABLES)].to_numpy()
    frozen_mean = np.nanmean(frozen_sample, axis=0)
    first, last = pd.Period(first_target, freq="Q"), pd.Period(last_target, freq="Q")
    rows: list[dict[str, Any]] = []
    for origin_index in range(window - 1, len(frame) - 1):
        origin = frame.index[origin_index]
        if origin + 4 < first or origin + 1 > last:
            continue
        sample = data[origin_index + 1 - window : origin_index + 1]
        if np.min(np.isfinite(sample).sum(axis=0)) < int(0.9 * window):
            continue
        mean = np.nanmean(sample, axis=0)
        history, _ = filtering(solution, sample, mean)
        state = history[-1]["state"]
        frozen_state = None
        if origin >= pd.Period("2007Q4", freq="Q"):
            frozen_history, _ = filtering(solution, sample, frozen_mean)
            frozen_state = frozen_history[-1]["state"]
        for horizon in (1, 4):
            target_index = origin_index + horizon
            if target_index >= len(frame):
                continue
            target = frame.index[target_index]
            if not first <= target <= last:
                continue
            forward = np.linalg.matrix_power(solution.T, horizon)
            forecast = mean + loading @ forward @ state
            frozen_forecast = (
                frozen_mean + loading @ forward @ frozen_state
                if frozen_state is not None
                else np.full(2, np.nan)
            )
            for j, variable in enumerate(VARIABLES):
                actual = data[target_index, j]
                if not np.isfinite(actual):
                    continue
                available = np.flatnonzero(np.isfinite(sample[:, j]))
                latest = int(available[-1])
                rows.append(
                    {
                        "origin": str(origin),
                        "target": str(target),
                        "horizon": horizon,
                        "variable": variable,
                        "observed": float(actual),
                        "model": float(forecast[j]),
                        "persistence": float(sample[latest, j]),
                        "training_mean": float(mean[j]),
                        "frozen_model": float(frozen_forecast[j]),
                        "window_start": str(frame.index[origin_index + 1 - window]),
                        "window_end": str(origin),
                        "window_quarters": window,
                        "persistence_age": window - 1 - latest,
                        "inflation_offset": float(mean[0]),
                        "rate_offset": float(mean[1]),
                    }
                )
    return pd.DataFrame(rows)


def scores(predicted: pd.DataFrame, draws: int = 1500, *,
           rng: np.random.Generator | None = None) -> pd.DataFrame:
    """Summarize every declared period with paired calendar-block uncertainty.

    RMSE uses annualized log percentage points. Positive skill means lower
    model MSE than its baseline. Resampling retains all calendar positions,
    including missing inflation targets, and uses the same draws for methods.
    """
    if rng is None:
        rng = np.random.default_rng(SEED)
    rows: list[dict[str, Any]] = []
    targets = pd.PeriodIndex(predicted.target, freq="Q")
    for label, start, end in PERIODS:
        subset = predicted[(targets >= pd.Period(start)) & (targets <= pd.Period(end))]
        for (variable, horizon), group in subset.groupby(["variable", "horizon"], sort=True):
            indexed = group.set_index("target")
            grid = pd.period_range(indexed.index.min(), indexed.index.max(), freq="Q").astype(str)
            indexed = indexed.reindex(grid)
            errors = {
                name: (indexed[name] - indexed.observed).to_numpy()
                for name in ["model", "persistence", "training_mean", "frozen_model"]
            }
            mse = {
                name: float(np.nanmean(e * e)) if np.isfinite(e).any() else float("nan")
                for name, e in errors.items()
            }
            row: dict[str, Any] = {
                "period": label,
                "start": start,
                "end": end,
                "variable": variable,
                "horizon": int(horizon),
                "n": len(group),
                "calendar_quarters": len(grid),
                "model_bias": float(np.nanmean(errors["model"])),
                **{f"{name}_rmse": float(np.sqrt(value)) for name, value in mse.items()},
                "skill_vs_persistence": 1 - mse["model"] / mse["persistence"],
                "skill_vs_mean": 1 - mse["model"] / mse["training_mean"],
            }
            frozen_mask = np.isfinite(errors["frozen_model"]) & np.isfinite(errors["model"])
            row["frozen_comparison_n"] = int(frozen_mask.sum())
            row["adaptive_rmse_on_frozen_targets"] = (
                float(np.sqrt(np.mean(errors["model"][frozen_mask] ** 2)))
                if frozen_mask.any()
                else float("nan")
            )
            for block in (2, 4):
                contrasts = []
                for _ in range(draws):
                    take = indices(len(grid), block, rng)
                    a, b, c = [
                        errors[name][take] for name in ["model", "persistence", "training_mean"]
                    ]
                    if np.isfinite(a).any():
                        contrasts.append([np.nanmean(a * a - b * b), np.nanmean(a * a - c * c)])
                ci = np.quantile(contrasts, [0.025, 0.975], axis=0)
                for k, baseline in enumerate(["persistence", "mean"]):
                    row[f"mse_difference_vs_{baseline}_block{block}_lo"] = float(ci[0, k])
                    row[f"mse_difference_vs_{baseline}_block{block}_hi"] = float(ci[1, k])
            rows.append(row)
    return pd.DataFrame(rows)


def figures(root: Path, frame: pd.DataFrame, metrics: pd.DataFrame) -> None:
    """Plot the observed history and all period-specific forecast comparisons."""
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.2), constrained_layout=True)
    for j, variable in enumerate(VARIABLES):
        ax = axes[0, j]
        display = frame.loc["1975Q1":"2026Q3"]
        ax.plot(display.index.to_timestamp(), display[variable], color="#24465b", lw=1.2)
        ax.axhline(0, color="#777777", lw=0.6)
        ax.set_title(
            "Observed CPI inflation" if variable == "inflation" else "Observed federal funds rate"
        )
        ax.set_ylabel("Annualized log percentage points")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.15)
        ax = axes[1, j]
        chosen = metrics[(metrics.variable == variable) & (metrics.horizon == 1)].set_index(
            "period"
        )
        labels = [r[0] for r in PERIODS]
        positions = np.arange(len(labels))
        for offset, name, title, color in [
            (-0.26, "model", "Model", "#087e8b"),
            (0, "persistence", "Persistence", "#c98738"),
            (0.26, "training_mean", "Trailing mean", "#88749d"),
        ]:
            ax.bar(
                positions + offset,
                chosen.loc[labels, name + "_rmse"],
                width=0.25,
                color=color,
                label=title,
            )
        ax.set_xticks(positions, labels, rotation=35, ha="right")
        ax.set_title("One-quarter forecast error by period")
        ax.set_ylabel("RMSE; lower is better")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8)
    fig.suptitle(
        "Historical diagnostic: fixed dynamics, observation means updated from preceding 20 years",
        fontsize=12,
    )
    fig.savefig(root / "figures/eolie_history_periods.pdf")
    fig.savefig(root / "figures/eolie_history_periods.png", dpi=170)
    plt.close(fig)


def main() -> None:
    """Run the predeclared historical protocol and record its evidence."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    frame = read_observations(root)
    solution = solve()
    predicted = predictions(frame, solution)
    predicted.to_csv(root / "results/eolie_history_predictions.csv", index=False)
    metrics = scores(predicted)
    metrics.to_csv(root / "results/eolie_history_metrics.csv", index=False)
    metric_json = metrics.to_json(orient="records")
    assert metric_json is not None
    summary = {
        "protocol": "docs/eolie_history_protocol.md",
        "window_quarters": 80,
        "seed": SEED,
        "bootstrap_draws_per_block": 1500,
        "structural_model": "Fixed source calibration and source current-inflation policy",
        "measurement": "Trailing-window means, source dynamics; common scale immaterial for point forecasts",
        "scope": "Current-vintage retrospective historical diagnostic; early periods are source-informed",
        "metrics": json.loads(metric_json),
        "source_model_sha256": hashlib.sha256(
            (root / "src/eolie/model.py").read_bytes()
        ).hexdigest(),
    }
    (root / "results/eolie_history_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    figures(root, frame, metrics)
    print(
        metrics[
            [
                "period",
                "variable",
                "horizon",
                "n",
                "model_rmse",
                "persistence_rmse",
                "training_mean_rmse",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
