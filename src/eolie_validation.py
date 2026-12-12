"""External inflation/rate prediction check for the Eo--Lie baseline model.

The structural equations and policy rule stay at source calibration. Only two
observation means and one common innovation-scale multiplier use training data.
The policy-counterfactual implementation is deliberately not estimated here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, cast

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy.stats import multivariate_normal

from eolie.model import Params, Policy, Solution, solve

Array = NDArray[np.float64]
VARIABLES = ("inflation", "rate")
SEED = 20261201
WINDOWS = {
    "primary_postpublication": ("2022Q3", "2026Q3"),
    "secondary_retrospective": ("2017Q1", "2019Q4"),
}


def observations(root: Path) -> pd.DataFrame:
    """Build complete-quarter CPI inflation and effective policy-rate data.

    Parameters
    ----------
    root : Path
        Project directory containing the retained FRED snapshots.

    Returns
    -------
    pandas.DataFrame
        Annualized log percentage-point observables and source monthly counts.
    """
    series = {}
    counts = {}
    for name in ("CPIAUCSL", "FEDFUNDS"):
        raw = pd.read_csv(root / "data/eolie_validation" / f"{name}.csv")
        raw[name] = pd.to_numeric(raw[name], errors="coerce")
        raw["quarter"] = pd.to_datetime(raw["observation_date"]).dt.to_period("Q")
        grouped = raw.groupby("quarter")[name]
        series[name] = grouped.mean().where(grouped.count() == 3)
        counts[name] = grouped.count()
    frame = pd.DataFrame(series)
    frame["inflation"] = 400.0 * np.log(frame["CPIAUCSL"]).diff()
    frame["rate"] = 400.0 * np.log1p(frame["FEDFUNDS"] / 400.0)
    frame["cpi_months"] = counts["CPIAUCSL"]
    frame["rate_months"] = counts["FEDFUNDS"]
    frame = frame.loc["1954Q3":"2026Q3"]
    frame.to_csv(root / "results/eolie_validation_observations.csv", index_label="quarter")
    return frame


def filtering(
    solution: Solution, values: Array, mean: Array, multiplier: float = 1.0
) -> tuple[list[dict[str, Any]], float]:
    """Causally filter observations from a stationary initial distribution.

    Parameters
    ----------
    solution : Solution
        Fixed equilibrium dynamics, with source innovation standard deviations.
    values : ndarray
        Time-by-two observations in annualized log percentage points.
    mean : ndarray
        Fixed two-element measurement offset.
    multiplier : float
        Common multiplier of source innovation standard deviations.

    Returns
    -------
    history : list
        Priors, innovations, posterior states, and posterior covariances.
    standardized_ss : float
        Sum of innovation Mahalanobis squares at the supplied multiplier.
    """
    transition = solution.T
    loading = 400.0 * solution.H[[0, 2]]
    process = solution.B @ solution.B.T * multiplier**2
    state = np.zeros(len(transition))
    covariance = solution.cov * multiplier**2
    history = []
    standardized_ss = 0.0
    for value in values:
        prediction = mean + loading @ state
        error = value - prediction
        forecast_cov = loading @ covariance @ loading.T
        available = np.isfinite(value)
        active_loading = loading[available]
        active_cov = forecast_cov[np.ix_(available, available)]
        active_error = error[available]
        if available.any():
            gain = np.linalg.solve(active_cov, active_loading @ covariance).T
            standardized_ss += float(active_error @ np.linalg.solve(active_cov, active_error))
            log_score = float(multivariate_normal.logpdf(active_error, cov=active_cov))
            filtered = state + gain @ active_error
            filtered_cov = covariance - gain @ active_loading @ covariance
        else:
            log_score = 0.0
            filtered, filtered_cov = state.copy(), covariance.copy()
        filtered_cov = (filtered_cov + filtered_cov.T) / 2
        history.append(
            {
                "prediction": prediction,
                "error": error,
                "forecast_cov": forecast_cov,
                "state": filtered,
                "covariance": filtered_cov,
                "log_score": log_score,
            }
        )
        state = transition @ filtered
        covariance = transition @ filtered_cov @ transition.T + process
        covariance = (covariance + covariance.T) / 2
    return history, standardized_ss


def fit_measurement(solution: Solution, values: Array) -> tuple[Array, float]:
    """Estimate observation means and the conditional common volatility scale."""
    mean = values.mean(axis=0)
    _, ss = filtering(solution, values, mean)
    return mean, float(np.sqrt(ss / values.size))


def indices(n: int, block: int, rng: np.random.Generator) -> NDArray[np.int64]:
    """Return one paired circular-block resample, preserving within-block order."""
    starts = rng.integers(0, n, size=int(np.ceil(n / block)))
    return np.concatenate([(start + np.arange(block)) % n for start in starts])[:n]


def parameter_intervals(
    solution: Solution, values: Array, rng: np.random.Generator, draws: int = 400
) -> dict[str, Any]:
    """Conditional training-data block-bootstrap intervals for fitted quantities."""
    summaries = {}
    for block in (4, 8):
        fits = np.array(
            [
                np.r_[*fit_measurement(solution, values[indices(len(values), block, rng)])]
                for _ in range(draws)
            ]
        )
        summaries[f"block_{block}"] = {
            name: list(map(float, np.quantile(fits[:, j], [0.025, 0.975])))
            for j, name in enumerate(("inflation_mean", "rate_mean", "shock_scale"))
        }
    summaries["method"] = (
        "Percentile circular-block bootstrap of the training observations; "
        "400 resamples per block length, re-estimating both means and the common scale. "
        "Conditional on source structure, revised vintage, and the measurement map."
    )
    return summaries


def parametric_parameter_intervals(
    solution: Solution,
    mean: Array,
    multiplier: float,
    n: int,
    rng: np.random.Generator,
    draws: int = 400,
) -> dict[str, Any]:
    """Refit whole simulated paths to obtain conditional parameter intervals.

    Simulations preserve the source dynamic law rather than joining blocks of
    observed levels, which can create artificial innovations at block borders.
    """
    eigenvalues, vectors = np.linalg.eigh(solution.cov)
    initial_loading = vectors @ np.diag(np.sqrt(np.maximum(eigenvalues, 0))) * multiplier
    loading = 400.0 * solution.H[[0, 2]]
    fits = []
    for _ in range(draws):
        state = initial_loading @ rng.normal(size=len(solution.T))
        values = []
        for _ in range(n):
            values.append(mean + loading @ state)
            state = solution.T @ state + multiplier * solution.B @ rng.normal(size=3)
        fitted_mean, fitted_scale = fit_measurement(solution, np.asarray(values))
        fits.append(np.r_[fitted_mean, fitted_scale])
    fits = np.asarray(fits)
    return {
        "intervals": {
            name: list(map(float, np.quantile(fits[:, j], [0.025, 0.975])))
            for j, name in enumerate(("inflation_mean", "rate_mean", "shock_scale"))
        },
        "bootstrap_medians": dict(
            zip(("inflation_mean", "rate_mean", "shock_scale"), map(float, np.median(fits, axis=0)))
        ),
        "draws": draws,
        "method": "Percentile parametric bootstrap: simulate stationary Gaussian paths of training length from the fitted baseline, refit both sample means and the common innovation multiplier on each path. Conditional on fixed source parameters and measurement assumptions; finite-draw quantiles are approximate.",
    }


def forecast_window(
    solution: Solution,
    frame: pd.DataFrame,
    mean: Array,
    multiplier: float,
    label: str,
    start: str,
    end: str,
) -> pd.DataFrame:
    """Forecast within an episode without using future outcomes or ELB filtering."""
    first_origin = cast(pd.Period, pd.Period(start, freq="Q")) - 1
    episode = frame.loc[first_origin : pd.Period(end, freq="Q")]
    expected = pd.period_range(first_origin, end, freq="Q")
    if not episode.index.equals(expected):
        raise ValueError(f"Incomplete quarterly panel for {label}")
    values = episode[list(VARIABLES)].to_numpy()
    history, _ = filtering(solution, values, mean, multiplier)
    loading = 400.0 * solution.H[[0, 2]]
    process = solution.B @ solution.B.T * multiplier**2
    rows = []
    latest = np.full(2, np.nan)
    latest_t = np.full(2, -1, dtype=int)
    for t, posterior in enumerate(history):
        available = np.isfinite(values[t])
        latest[available] = values[t, available]
        latest_t[available] = t
        state = posterior["state"].copy()
        covariance = posterior["covariance"].copy()
        for horizon in range(1, 5):
            if t + horizon >= len(episode):
                break
            state = solution.T @ state
            covariance = solution.T @ covariance @ solution.T.T + process
            if horizon not in (1, 4):
                continue
            prediction = mean + loading @ state
            variance = np.diag(loading @ covariance @ loading.T)
            target = values[t + horizon]
            for j, variable in enumerate(VARIABLES):
                if not np.isfinite(target[j]) or not np.isfinite(latest[j]):
                    continue
                for model, predicted in (
                    ("eolie", prediction[j]),
                    ("persistence", latest[j]),
                    ("training_mean", mean[j]),
                ):
                    rows.append(
                        {
                            "window": label,
                            "model": model,
                            "variable": variable,
                            "horizon": horizon,
                            "origin": str(episode.index[t]),
                            "target": str(episode.index[t + horizon]),
                            "observed": float(target[j]),
                            "prediction": float(predicted),
                            "latest_observation_age_quarters": int(t - latest_t[j]),
                            "error": float(predicted - target[j]),
                            "predictive_sd": float(np.sqrt(max(variance[j], 0)))
                            if model == "eolie"
                            else np.nan,
                        }
                    )
    return pd.DataFrame(rows)


def metrics(predictions: pd.DataFrame, rng: np.random.Generator) -> list[dict[str, Any]]:
    """Compute paired model-versus-persistence errors and block intervals."""
    rows = []
    for key, group in predictions.groupby(["window", "variable", "horizon"]):
        assert isinstance(key, tuple) and len(key) == 3
        window, variable, horizon = key
        paired = group.pivot(index="target", columns="model", values="error")
        quarter_grid = pd.period_range(paired.index.min(), paired.index.max(), freq="Q").astype(str)
        paired = paired.reindex(quarter_grid)
        error = paired["eolie"].to_numpy()
        baseline = paired["persistence"].to_numpy()
        constant = paired["training_mean"].to_numpy()
        row: dict[str, Any] = {
            "window": window,
            "variable": variable,
            "horizon": int(horizon),
            "n": int(np.isfinite(error).sum()),
            "calendar_quarters": len(paired),
            "model_rmse": float(np.sqrt(np.nanmean(error**2))),
            "persistence_rmse": float(np.sqrt(np.nanmean(baseline**2))),
            "training_mean_rmse": float(np.sqrt(np.nanmean(constant**2))),
            "model_bias": float(np.nanmean(error)),
            "model_minus_persistence_mse": float(np.nanmean(error**2 - baseline**2)),
            "model_minus_training_mean_mse": float(np.nanmean(error**2 - constant**2)),
        }
        for block in (2, 4):
            stats = []
            for _ in range(3000):
                take = indices(len(paired), block, rng)
                a, b, c = error[take], baseline[take], constant[take]
                stats.append(
                    [
                        np.sqrt(np.nanmean(a * a)),
                        np.sqrt(np.nanmean(b * b)),
                        np.nanmean(a * a - b * b),
                        np.sqrt(np.nanmean(c * c)),
                        np.nanmean(a * a - c * c),
                        np.nanmean(a),
                    ]
                )
            intervals = np.quantile(stats, [0.025, 0.975], axis=0)
            for j, name in enumerate(
                (
                    "model_rmse",
                    "persistence_rmse",
                    "mse_difference",
                    "training_mean_rmse",
                    "mse_difference_vs_training_mean",
                    "model_bias",
                )
            ):
                row[f"{name}_ci_block{block}"] = list(map(float, intervals[:, j]))
        m = group[group.model == "eolie"]
        row["conditional_95pct_coverage"] = float(
            (m.error.abs() <= 1.959964 * m.predictive_sd).mean()
        )
        rows.append(row)
    return rows


def verify_filter(solution: Solution, mean: Array, values: Array) -> dict[str, float]:
    """Compare the recursive likelihood with an independent dense Gaussian."""
    n = min(7, len(values))
    loading = 400.0 * solution.H[[0, 2]]
    cov = np.zeros((2 * n, 2 * n))
    for i in range(n):
        for j in range(i, n):
            cross = loading @ solution.cov @ np.linalg.matrix_power(solution.T, j - i).T @ loading.T
            cov[2 * i : 2 * i + 2, 2 * j : 2 * j + 2] = cross
            cov[2 * j : 2 * j + 2, 2 * i : 2 * i + 2] = cross.T
    dense = multivariate_normal.logpdf((values[:n] - mean).ravel(), cov=cov)
    history, _ = filtering(solution, values[:n], mean)
    difference = abs(float(dense) - sum(row["log_score"] for row in history))
    if difference > 1e-8:
        raise AssertionError(difference)
    original, _ = filtering(solution, values[:n], mean, 1)
    rescaled, _ = filtering(solution, values[:n], mean, 2)
    scale_error = max(
        float(np.max(abs(a["prediction"] - b["prediction"]))) for a, b in zip(original, rescaled)
    )
    perturbed = values[:n].copy()
    perturbed[4:] += np.array([50.0, -30.0])
    future_changed, _ = filtering(solution, perturbed, mean)
    future_error = max(
        float(np.max(abs(a["prediction"] - b["prediction"])))
        for a, b in zip(history[:4], future_changed[:4])
    )
    missing = values[:n].copy()
    missing[3, 0] = np.nan
    partial, _ = filtering(solution, missing, mean)
    # A scalar rate update is the independent expression for the missing-CPI quarter.
    prior_state = solution.T @ partial[2]["state"]
    prior_cov = solution.T @ partial[2]["covariance"] @ solution.T.T + solution.B @ solution.B.T
    rate_loading = loading[1]
    scalar_gain = prior_cov @ rate_loading / (rate_loading @ prior_cov @ rate_loading)
    expected_state = prior_state + scalar_gain * (
        missing[3, 1] - mean[1] - rate_loading @ prior_state
    )
    missing_error = float(np.max(abs(expected_state - partial[3]["state"])))
    if max(scale_error, future_error, missing_error) > 1e-9:
        raise AssertionError("Filter timing or scaling check failed")
    return {
        "dense_vs_recursive_loglik_error": difference,
        "common_scale_point_prediction_invariance_error": scale_error,
        "future_perturbation_prefix_prediction_error": future_error,
        "missing_inflation_vs_scalar_rate_update_error": missing_error,
    }


def plot_results(root: Path, predictions: pd.DataFrame, rows: list[dict[str, Any]]) -> None:
    """Save a self-contained external-check figure in PNG and PDF."""
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.5), constrained_layout=True)
    primary = predictions[predictions.window == "primary_postpublication"]
    colors = {"eolie": "#157c8a", "persistence": "#c77d35", "training_mean": "#8b739b"}
    labels = {"eolie": "Model", "persistence": "Persistence", "training_mean": "Training mean"}
    for j, variable in enumerate(VARIABLES):
        ax = axes[0, j]
        sample = primary[(primary.variable == variable) & (primary.horizon == 1)]
        model = sample[sample.model == "eolie"]
        full_quarters = pd.period_range(*WINDOWS["primary_postpublication"], freq="Q")
        dates = full_quarters.to_timestamp()
        model = (
            model.assign(quarter=pd.PeriodIndex(model.target, freq="Q"))
            .set_index("quarter")
            .reindex(full_quarters)
        )
        ax.plot(dates, model.observed, color="#263b4a", lw=2, label="Observed")
        for name, frame in sample.groupby("model"):
            frame = (
                frame.assign(quarter=pd.PeriodIndex(frame.target, freq="Q"))
                .set_index("quarter")
                .reindex(full_quarters)
            )
            ax.plot(
                dates,
                frame.prediction,
                color=colors[name],
                lw=1.6,
                ls={"eolie": "-", "persistence": "--", "training_mean": ":"}[name],
                label=labels[name],
            )
        ax.set_title("Inflation" if variable == "inflation" else "Effective federal funds rate")
        ax.set_ylabel("Annualized log percentage points")
        ax.tick_params(axis="x", rotation=30)
        ax.legend(frameon=False, fontsize=8)
        ax.grid(alpha=0.15)
        bottom = axes[1, j]
        selected = [
            r
            for r in rows
            if r["window"] == "primary_postpublication" and r["variable"] == variable
        ]
        selected.sort(key=lambda r: r["horizon"])
        for k, field in enumerate(("model_rmse", "persistence_rmse", "training_mean_rmse")):
            bottom.bar(
                np.arange(2) + (k - 1) * 0.25,
                [r[field] for r in selected],
                width=0.25,
                color=list(colors.values())[k],
                label=list(labels.values())[k],
            )
        bottom.set_xticks(range(2), [f"{r['horizon']}-quarter\n(n={r['n']})" for r in selected])
        bottom.set_ylabel("RMSE, annualized log percentage points")
        bottom.set_title("Lower forecast error is better")
        bottom.legend(frameon=False, fontsize=8)
        bottom.grid(axis="y", alpha=0.15)
    fig.suptitle("Independent later-data check: 2022Q3–2026Q3", fontsize=15)
    fig.savefig(root / "figures/eolie_validation_forecasts.png", dpi=180)
    fig.savefig(root / "figures/eolie_validation_forecasts.pdf")
    plt.close(fig)


def main() -> None:
    """Run the frozen validation protocol and save all evidence."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root.resolve()
    model_hash = hashlib.sha256((root / "src/eolie/model.py").read_bytes()).hexdigest()
    solution = solve(Params(), Policy())
    frame = observations(root)
    training = frame.loc["1984Q1":"2007Q4", list(VARIABLES)].to_numpy()
    if len(training) != 96:
        raise ValueError(f"Training panel has {len(training)} quarters, expected 96")
    mean, multiplier = fit_measurement(solution, training)
    print(f"Training means={mean}; common volatility multiplier={multiplier:.6f}", flush=True)
    rng = np.random.default_rng(SEED)
    block_intervals = parameter_intervals(solution, training, rng)
    intervals = parametric_parameter_intervals(solution, mean, multiplier, len(training), rng)
    predictions = pd.concat(
        [
            forecast_window(solution, frame, mean, multiplier, label, *dates)
            for label, dates in WINDOWS.items()
        ],
        ignore_index=True,
    )
    predictions.to_csv(root / "results/eolie_validation_predictions.csv", index=False)
    rows = metrics(predictions, np.random.default_rng(SEED + 1))
    pd.DataFrame(rows).to_csv(root / "results/eolie_validation_metrics.csv", index=False)
    out = {
        "protocol": "docs/eolie_validation.md",
        "training": ["1984Q1", "2007Q4"],
        "training_n": len(training),
        "measurement_units": "Annualized log percentage points",
        "observation_means": dict(zip(VARIABLES, map(float, mean))),
        "common_shock_sd_multiplier": multiplier,
        "parameter_intervals": intervals,
        "training_observation_block_bootstrap_diagnostic": block_intervals,
        "block_bootstrap_scale_warning": "Joining blocks of observed levels creates artificial changes and inflates innovation-scale estimates. Retained to disclose the failed uncertainty method; these scale quantiles are not used as parameter confidence intervals. The block mean intervals remain descriptive data-based sensitivity checks.",
        "source_params": asdict(solution.params),
        "source_policy": asdict(solution.policy),
        "source_model_sha256": model_hash,
        "source_file_changed_during_run": model_hash
        != hashlib.sha256((root / "src/eolie/model.py").read_bytes()).hexdigest(),
        "seeds": {"training_parameter_intervals": SEED, "forecast_error_intervals": SEED + 1},
        "metrics": rows,
        "checks": verify_filter(solution, mean, training),
        "interpretation": "External baseline-policy forecasting check; not validation of an unimplemented AIT intervention.",
        "training_mean_baseline_status": "Diagnostic added after primary persistence scores to distinguish structural predictive value from simple mean reversion; no evaluation refitting.",
        "forecast_bootstrap_timing": "Resample full quarterly target grids with paired NaNs for missing outcomes, so a missing quarter is not silently compressed out of a calendar block.",
        "limitations": "Revised-vintage data; fixed source propagation; source-informed training; small post-publication sample; no ELB or changing policy rule; CPI observation bridge; zero observation noise.",
    }
    (root / "results/eolie_validation_summary.json").write_text(json.dumps(out, indent=2) + "\n")
    plot_results(root, predictions, rows)
    print(
        pd.DataFrame(rows)[
            [
                "window",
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
