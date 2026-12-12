"""Training-selected, one-at-a-time diagnosis of historical rate forecasts.

The post-2007 data were already examined in prior work. New specification
choices use only pre-2008 observations, but their assessment is explicitly a
retrospective diagnostic, not a fresh blinded forecast competition.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from itertools import product
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from numpy.typing import NDArray

from .history import read_observations
from .model import Policy, Solution, solve

Array = NDArray[np.float64]
VARIABLES = ("inflation", "rate")
PERIODS = (
    ("All 2008–26", "2008Q1", "2026Q3"),
    ("2008Q4–15", "2008Q4", "2015Q4"),
    ("2016–19", "2016Q1", "2019Q4"),
    ("2020Q2–22Q1", "2020Q2", "2022Q1"),
    ("2022Q3–26", "2022Q3", "2026Q3"),
)
LABELS = {
    "source": "Original source",
    "policy": "Policy coefficients only",
    "means": "Observation means only",
    "state": "State history only",
    "persistence": "Persistence",
    "training_mean": "Training mean",
}
COLORS = ("#485969", "#167d8d", "#bd733b", "#8a6da1", "#a33a45", "#919191")


@dataclass(frozen=True)
class Specification:
    """One complete forecast rule; each diagnostic changes only one field group."""

    name: str = "source"
    policy: Policy = Policy()
    center: str = "fixed"
    history: int | str = 80


@lru_cache(maxsize=128)
def equilibrium(policy: Policy) -> Solution:
    """Solve each policy as a separate rational-expectations equilibrium."""
    return solve(policy=policy)


def filter_weights(solution: Solution, available: NDArray[np.bool_]) -> Array:
    """Independent causal Kalman map from demeaned observations to final state.

    With fixed dynamics and no measurement noise, the gain sequence depends
    on missingness, not observed values. Constructing its linear map avoids
    recomputing the covariance recursion at every rolling forecast origin.
    """
    if available.ndim != 2 or available.shape[1] != 2 or not len(available):
        raise ValueError("A nonempty time-by-two availability mask is required")
    transition = solution.T
    loading = 400.0 * solution.H[[0, 2]]
    covariance = solution.cov.copy()
    process = solution.B @ solution.B.T
    weights = np.zeros((len(transition), available.size))
    identity = np.eye(len(transition))
    for t, observed in enumerate(available):
        active = loading[observed]
        if observed.any():
            gain = np.linalg.solve(active @ covariance @ active.T, active @ covariance).T
            update = identity - gain @ active
            weights = update @ weights
            weights[:, 2 * t + np.flatnonzero(observed)] += gain
            covariance = update @ covariance
        covariance = (covariance + covariance.T) / 2
        if t < len(available) - 1:
            weights = transition @ weights
            covariance = transition @ covariance @ transition.T + process
            covariance = (covariance + covariance.T) / 2
    return weights


@lru_cache(maxsize=1024)
def cached_weights(policy: Policy, missingness: tuple[tuple[bool, bool], ...]) -> Array:
    """Cache only value-independent filtering maps, never historical outcomes."""
    return filter_weights(equilibrium(policy), np.asarray(missingness, dtype=bool))


def check_calendar(frame: pd.DataFrame) -> None:
    """Reject compressed calendar histories rather than shifting forecast horizons."""
    if not frame.index.equals(pd.period_range(frame.index[0], frame.index[-1], freq="Q")):
        raise ValueError("The quarterly calendar must be complete, with missing values retained")


def forecast_at(
    frame: pd.DataFrame, origin: pd.Period, spec: Specification, frozen_mean: Array
) -> tuple[dict[int, Array], Array]:
    """Produce one- and four-quarter projections using origin-only information."""
    check_calendar(frame)
    available = frame.loc[:origin, list(VARIABLES)]
    if not len(available) or available.index[-1] != origin:
        raise ValueError("The forecast origin must be present")
    mean = np.asarray(frozen_mean, dtype=float)
    if spec.center != "fixed":
        count = int(spec.center.removeprefix("trailing_"))
        mean = available.tail(count).mean().to_numpy()
    if spec.history == "expanding":
        sample = available.loc["1984Q1":].to_numpy()
    else:
        sample = available.tail(int(spec.history)).to_numpy()
    if not len(sample) or not np.isfinite(mean).all():
        raise ValueError("Insufficient observations for the declared specification")
    missingness = tuple(tuple(map(bool, row)) for row in np.isfinite(sample))
    weights = cached_weights(spec.policy, missingness)
    state = weights @ np.nan_to_num(sample - mean, nan=0).ravel()
    solution = equilibrium(spec.policy)
    loading = 400.0 * solution.H[[0, 2]]
    forecasts = {
        horizon: mean + loading @ np.linalg.matrix_power(solution.T, horizon) @ state
        for horizon in (1, 4)
    }
    return forecasts, mean


def predict(
    frame: pd.DataFrame,
    specs: dict[str, Specification],
    frozen_mean: Array,
    first_origin: str,
    first_target: str,
    last_target: str,
) -> pd.DataFrame:
    """Forecast paired targets without using realized target values in predictions."""
    check_calendar(frame)
    rows = []
    for origin in frame.index:
        if origin < pd.Period(first_origin) or origin >= pd.Period(last_target):
            continue
        forecasts = {
            name: forecast_at(frame, origin, spec, frozen_mean)[0] for name, spec in specs.items()
        }
        last = frame.loc[:origin, list(VARIABLES)].ffill().iloc[-1].to_numpy()
        for horizon in (1, 4):
            target = origin + horizon
            if not pd.Period(first_target) <= target <= pd.Period(last_target):
                continue
            if target not in frame.index:
                continue
            for j, variable in enumerate(VARIABLES):
                rows.append(
                    {
                        "origin": str(origin),
                        "target": str(target),
                        "horizon": horizon,
                        "variable": variable,
                        "observed": float(frame.loc[target, variable]),
                        "persistence": float(last[j]),
                        "training_mean": float(frozen_mean[j]),
                        **{name: float(values[horizon][j]) for name, values in forecasts.items()},
                    }
                )
    return pd.DataFrame(rows)


def candidate_menus() -> dict[str, list[Specification]]:
    """Declared grids, with the source first to retain it on an exact score tie."""
    baseline = Specification()
    policies = [baseline]
    for rho, pi, x in product((0.6, 0.8, 0.9, 0.95, 0.98), (1.25, 1.5, 2), (0.25, 0.5, 1)):
        policy = Policy(rho=rho, phi_pi=pi, phi_x=x)
        if policy != baseline.policy:
            policies.append(replace(baseline, name=f"rho{rho}_pi{pi}_x{x}", policy=policy))
    return {
        "policy": policies,
        "means": [baseline]
        + [replace(baseline, name=f"trailing_{n}", center=f"trailing_{n}") for n in (40, 80)],
        "state": [baseline]
        + [replace(baseline, name=f"history_{n}", history=n) for n in (1, 4, 20, "expanding")],
    }


def select_specifications(frame: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Choose separate changes using only pre-2008 four-quarter rate errors."""
    training = frame.loc[:"2007Q4"].copy()
    mean = training.loc["1984Q1":"1995Q4", list(VARIABLES)].mean().to_numpy()
    selected = {"source": Specification()}
    records = []
    for family, candidates in candidate_menus().items():
        best, best_score = candidates[0], np.inf
        for candidate in candidates:
            record = {"family": family, "candidate": candidate.name, **asdict(candidate)}
            try:
                predictions = predict(
                    training, {"model": candidate}, mean, "1995Q4", "1996Q4", "2007Q4"
                )
                for variable, horizon in product(VARIABLES, (1, 4)):
                    group = predictions[
                        (predictions.variable == variable) & (predictions.horizon == horizon)
                    ]
                    error = group.model - group.observed
                    record[f"{variable}_h{horizon}_mse"] = float(np.nanmean(error**2))
                    record[f"{variable}_h{horizon}_n"] = int(np.isfinite(error).sum())
                score = float(record["rate_h4_mse"])
                record["status"] = "success"
                if score < best_score:
                    best, best_score = candidate, score
            except (ValueError, np.linalg.LinAlgError) as error:
                record["status"] = "failed"
                record["error"] = str(error)
            records.append(record)
        if not np.isfinite(best_score):
            raise ValueError(f"Every candidate failed in {family}")
        selected[family] = replace(best, name=family)
    return selected, pd.DataFrame(records)


def scores(predictions: pd.DataFrame, methods: list[str]) -> pd.DataFrame:
    """Score all methods on identical available targets in every declared period."""
    dates = pd.PeriodIndex(predictions.target, freq="Q")
    records = []
    for label, start, end in PERIODS:
        subset = predictions[(dates >= pd.Period(start)) & (dates <= pd.Period(end))]
        for (variable, horizon), group in subset.groupby(["variable", "horizon"]):
            keep = np.isfinite(group[["observed", *methods]]).all(axis=1)
            for method in methods:
                errors = (group.loc[keep, method] - group.loc[keep, "observed"]).to_numpy()
                records.append(
                    {
                        "period": label,
                        "variable": variable,
                        "horizon": int(horizon),
                        "method": method,
                        "n": len(errors),
                        "rmse": float(np.sqrt(np.mean(errors**2))),
                        "mae": float(np.mean(np.abs(errors))),
                        "bias": float(np.mean(errors)),
                    }
                )
    return pd.DataFrame(records)


def uncertainty(predictions: pd.DataFrame, draws: int = 1000, *,
                rng: np.random.Generator | None = None) -> dict:
    """Paired four-quarter calendar-block error differences for the primary outcome."""
    subset = predictions[(predictions.variable == "rate") & (predictions.horizon == 4)]
    frame = subset.set_index("target")
    frame = frame.reindex(
        pd.period_range(frame.index.min(), frame.index.max(), freq="Q").astype(str)
    )
    if rng is None:
        rng = np.random.default_rng(20261203)
    errors = frame[["source", "policy", "means", "state", "persistence"]].sub(
        frame.observed, axis=0
    )
    take = np.concatenate(
        [
            (rng.integers(0, len(frame), (draws, 1)) + np.arange(4)) % len(frame)
            for _ in range(int(np.ceil(len(frame) / 4)))
        ],
        axis=1,
    )[:, : len(frame)]
    result = {}
    for method in ("source", "policy", "means", "state"):
        for comparator in ("source", "persistence"):
            contrast = (errors[method] ** 2 - errors[comparator] ** 2).to_numpy()
            distribution = np.nanmean(contrast[take], axis=1)
            result[f"{method}_minus_{comparator}"] = {
                "mse_difference": float(np.nanmean(contrast)),
                "ci95": np.nanquantile(distribution, [0.025, 0.975]).tolist(),
            }
    return {"draws": draws, "block_quarters": 4, "seed": 20261203, "contrasts": result}


def make_figure(root: Path, predictions: pd.DataFrame, metrics: pd.DataFrame) -> None:
    """Show predictive gains and inflation tradeoffs without hiding losing episodes."""
    fig, axes = plt.subplots(2, 2, figsize=(11.6, 7.3), constrained_layout=True)
    methods = list(LABELS)[:5]
    pooled = metrics[(metrics.period == "All 2008–26") & (metrics.horizon == 4)]
    for ax, variable in zip(axes[0], VARIABLES):
        shown = pooled[pooled.variable == variable].set_index("method")
        ax.barh(np.arange(len(methods)), shown.loc[methods, "rmse"], color=COLORS[:5])
        ax.set_yticks(np.arange(len(methods)), [LABELS[m] for m in methods], fontsize=9)
        ax.invert_yaxis()
        ax.set_title(f"Four-quarter {variable} RMSE")
        ax.set_xlabel("Annualized log percentage points; lower is better")
    for ax, origin in zip(axes[1], ("2009Q1", "2020Q2")):
        group = predictions[(predictions.variable == "rate") & (predictions.origin == origin)]
        for method, color in zip(methods, COLORS[:5]):
            ax.plot(group.horizon, group[method], "o-", label=LABELS[method], color=color)
        ax.plot(group.horizon, group.observed, "kx", ms=8, label="Later observed")
        ax.set_title(f"Rate projections made in {origin}")
        ax.set_xticks([1, 4], ["Next quarter", "One year ahead"])
        ax.set_ylabel("Annualized log percentage points")
    axes[1, 1].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1, 1))
    for ax in axes.ravel():
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x" if ax in axes[0] else "y", alpha=0.15)
    fig.suptitle(
        "Historical forecast diagnosis: each change selected using pre-2008 data only\n"
        "Source/state paths overlap; these linear projections can cross zero",
        fontsize=11,
    )
    for suffix in ("pdf", "png"):
        fig.savefig(root / f"figures/eolie_forecast_diagnosis.{suffix}", dpi=170)
    plt.close(fig)


def run(root: Path) -> dict:
    """Execute the recorded diagnostic without modifying prior empirical outputs."""
    protocol = root / "docs/eolie_forecast_diagnosis_protocol.md"
    if not protocol.exists():
        raise FileNotFoundError("Record the diagnostic protocol before scoring")
    frame = read_observations(root)
    selected, development = select_specifications(frame)
    mean = frame.loc["1984Q1":"2007Q4", list(VARIABLES)].mean().to_numpy()
    predictions = predict(frame, selected, mean, "2007Q4", "2008Q1", "2026Q3")
    methods = [*selected, "persistence", "training_mean"]
    metrics = scores(predictions, methods)
    metrics_json = metrics.to_json(orient="records")
    assert metrics_json is not None
    summary = {
        "question": "Which single, training-selected change helps historical rate projections?",
        "scope": "Retrospective current-vintage diagnostic; post-2007 scores were already known.",
        "selection_target": "Four-quarter rate MSE, targets 1996Q4–2007Q4 only",
        "development_mean_sample": "1984Q1–1995Q4",
        "assessment_mean_sample": "1984Q1–2007Q4",
        "assessment_mean": dict(zip(VARIABLES, mean.tolist())),
        "selected": {name: asdict(spec) for name, spec in selected.items()},
        "candidate_count": len(development),
        "failed_candidates": int((development.status != "success").sum()),
        "primary_uncertainty": uncertainty(predictions),
        "metrics": json.loads(metrics_json),
        "examples": json.loads(
            predictions[
                predictions.origin.isin(["2009Q1", "2020Q2"])
                & (predictions.variable == "rate")
                & (predictions.horizon == 4)
            ].to_json(orient="records")
        ),
        "sha256": {
            name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in (
                "docs/eolie_forecast_diagnosis_protocol.md",
                "results/eolie_validation_observations.csv",
                "src/eolie/forecast_diagnosis.py",
            )
        },
    }
    development.to_csv(root / "results/eolie_forecast_diagnosis_development.csv", index=False)
    predictions.to_csv(root / "results/eolie_forecast_diagnosis_predictions.csv", index=False)
    metrics.to_csv(root / "results/eolie_forecast_diagnosis_metrics.csv", index=False)
    (root / "results/eolie_forecast_diagnosis_summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    make_figure(root, predictions, metrics)
    return summary


def main() -> None:
    """Run all diagnosis stages and report the frozen selected specifications."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    report = run(args.root.resolve())
    print(json.dumps({"selected": report["selected"], "examples": report["examples"]}, indent=2))


if __name__ == "__main__":
    main()
