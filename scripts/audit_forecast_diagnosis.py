"""Independently reconstruct the historical forecast diagnostic and its scores.

Forecasts use a direct scalar-observation Kalman recursion with Joseph
covariance updates, not the diagnostic's cached linear-map implementation.
Only the common structural equilibrium solver is shared.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from eolie.model import Policy, solve

VARIABLES = ("inflation", "rate")
PERIODS = {
    "All 2008–26": ("2008Q1", "2026Q3"),
    "2008Q4–15": ("2008Q4", "2015Q4"),
    "2016–19": ("2016Q1", "2019Q4"),
    "2020Q2–22Q1": ("2020Q2", "2022Q1"),
    "2022Q3–26": ("2022Q3", "2026Q3"),
}


@lru_cache(maxsize=128)
def solution(policy: Policy):
    """Reuse structural solutions only; state estimation is independently coded."""
    return solve(policy=policy)


def direct_forecast(data: pd.DataFrame, origin: pd.Period, spec: dict,
                    fixed_mean: np.ndarray) -> dict[int, np.ndarray]:
    """Sequential exact-observation updates with an origin-only information set."""
    past = data.loc[:origin, list(VARIABLES)]
    if spec["center"] == "fixed":
        mean = fixed_mean.copy()
    else:
        length = int(spec["center"].split("_")[-1])
        mean = np.nanmean(past.to_numpy()[-length:], axis=0)
    if spec["history"] == "expanding":
        values = past.loc["1984Q1":].to_numpy()
    else:
        values = past.to_numpy()[-int(spec["history"]):]
    s = solution(Policy(**spec["policy"]))
    h = s.H[[0, 2]] * 400
    state = np.zeros(len(s.T))
    covariance = s.cov.copy()
    eye = np.eye(len(state))
    for row in values:
        for j, value in enumerate(row):
            if not np.isfinite(value):
                continue
            observation = h[j]
            variance = float(observation @ covariance @ observation)
            gain = covariance @ observation / variance
            state += gain * (value - mean[j] - observation @ state)
            update = eye - np.outer(gain, observation)
            covariance = update @ covariance @ update.T
            covariance = (covariance + covariance.T) / 2
        # Propagate after every update. The returned state is t+1, not t.
        state = s.T @ state
        covariance = s.T @ covariance @ s.T.T + s.B @ s.B.T
    out = {1: mean + h @ state}
    for _ in range(3):
        state = s.T @ state
    out[4] = mean + h @ state
    return out


def audit(root: Path) -> dict:
    """Check every saved endpoint, development MSE, metric, and block interval."""
    data = pd.read_csv(root / "results/eolie_validation_observations.csv")
    data.index = pd.PeriodIndex(data.pop("quarter"), freq="Q")
    assert data.index.equals(pd.period_range(data.index.min(), data.index.max(), freq="Q"))
    summary = json.loads((root / "results/eolie_forecast_diagnosis_summary.json").read_text())
    saved = pd.read_csv(root / "results/eolie_forecast_diagnosis_predictions.csv")
    development = pd.read_csv(root / "results/eolie_forecast_diagnosis_development.csv")
    metrics = pd.read_csv(root / "results/eolie_forecast_diagnosis_metrics.csv")
    mean = data.loc["1984Q1":"2007Q4", list(VARIABLES)].mean().to_numpy()
    mean_error = float(np.max(abs(mean - np.array([summary["assessment_mean"][v] for v in VARIABLES]))))
    assert mean_error < 1e-12
    assert len(saved) == 294 and len(development) == 53 and len(metrics) == 120
    assert not saved.duplicated(["origin", "horizon", "variable"]).any()
    maximum_prediction_error = 0.0
    maximum_persistence_error = 0.0
    maximum_observed_error = 0.0
    maximum_future_invariance_error = 0.0
    missing_rows = []
    for origin_text, rows in saved.groupby("origin", sort=True):
        origin = pd.Period(origin_text, freq="Q")
        independently_predicted = {name: direct_forecast(data, origin, spec, mean)
                                   for name, spec in summary["selected"].items()}
        for row in rows.itertuples(index=False):
            target = pd.Period(row.target, freq="Q")
            assert target == origin + row.horizon
            j = VARIABLES.index(row.variable)
            actual = float(data.loc[target, row.variable])
            if np.isfinite(actual):
                maximum_observed_error = max(maximum_observed_error, abs(actual-row.observed))
            else:
                assert np.isnan(row.observed)
                missing_rows.append({"origin": origin_text, "target": row.target,
                                     "variable": row.variable, "horizon": row.horizon})
            last = float(data.loc[:origin, row.variable].dropna().iloc[-1])
            maximum_persistence_error = max(maximum_persistence_error, abs(last-row.persistence))
            assert abs(row.training_mean-mean[j]) < 1e-12
            for name, forecasts in independently_predicted.items():
                maximum_prediction_error = max(maximum_prediction_error,
                                               abs(forecasts[row.horizon][j]-getattr(row, name)))
        if origin_text in ("2009Q1", "2020Q2", "2025Q4", "2026Q1"):
            perturbed = data.copy()
            perturbed.loc[origin+1:, list(VARIABLES)] = 10000
            for name, spec in summary["selected"].items():
                alternate = direct_forecast(perturbed, origin, spec, mean)
                maximum_future_invariance_error = max(maximum_future_invariance_error,
                    *(float(np.max(abs(alternate[h]-independently_predicted[name][h]))) for h in (1, 4)))
    assert maximum_prediction_error < 1e-8
    assert maximum_persistence_error < 1e-12
    assert maximum_observed_error < 1e-12
    assert maximum_future_invariance_error == 0

    # Reconstruct all menu candidates, scores, and winners using only pre-2008 data.
    train = data.loc[:"2007Q4"].copy()
    development_mean = train.loc["1984Q1":"1995Q4", list(VARIABLES)].mean().to_numpy()
    development_error = 0.0
    checked_candidates = []
    for row in development.itertuples(index=False):
        assert row.status == "success"
        spec = {"policy": ast.literal_eval(row.policy), "center": row.center, "history": row.history}
        values = {(v, h): [] for v in VARIABLES for h in (1, 4)}
        for target in pd.period_range("1996Q4", "2007Q4", freq="Q"):
            for horizon in (1, 4):
                origin = target-horizon
                forecast = direct_forecast(train, origin, spec, development_mean)[horizon]
                for j, variable in enumerate(VARIABLES):
                    values[variable, horizon].append(forecast[j]-train.loc[target, variable])
        local = {"family": row.family, "candidate": row.candidate, **spec}
        for (variable, horizon), errors in values.items():
            errors_array = np.array(errors)
            mse = float(np.nanmean(errors_array**2))
            n = int(np.isfinite(errors_array).sum())
            assert n == 45 == getattr(row, f"{variable}_h{horizon}_n")
            development_error = max(development_error, abs(mse-getattr(row, f"{variable}_h{horizon}_mse")))
            local[f"{variable}_h{horizon}_mse"] = mse
        checked_candidates.append(local)
    assert development_error < 1e-8
    winners = {}
    for family in ("policy", "means", "state"):
        winner = min([x for x in checked_candidates if x["family"] == family],
                     key=lambda item: item["rate_h4_mse"])
        chosen = summary["selected"][family]
        assert winner["policy"] == chosen["policy"]
        assert winner["center"] == chosen["center"]
        assert str(winner["history"]) == str(chosen["history"])
        winners[family] = winner
    policy_source = next(x for x in checked_candidates if x["family"] == "policy" and x["candidate"] == "source")
    inflation_development_ratio = winners["policy"]["inflation_h4_mse"] / policy_source["inflation_h4_mse"]
    assert inflation_development_ratio > 10

    # Independently score exactly common finite endpoint rows.
    methods = [*summary["selected"], "persistence", "training_mean"]
    metric_error = 0.0
    for row in metrics.itertuples(index=False):
        start, end = PERIODS[row.period]
        mask = (saved.target >= start) & (saved.target <= end) & saved.variable.eq(row.variable) & saved.horizon.eq(row.horizon)
        group = saved.loc[mask]
        paired = np.isfinite(group[["observed", *methods]].to_numpy()).all(axis=1)
        error = (group.loc[paired, row.method]-group.loc[paired, "observed"]).to_numpy()
        assert len(error) == row.n
        expected = [float(np.sqrt(np.mean(error**2))), float(np.mean(abs(error))), float(np.mean(error))]
        metric_error = max(metric_error, float(np.max(abs(np.array(expected)-[row.rmse, row.mae, row.bias]))))
    assert metric_error < 1e-12

    # Same declared calendar bootstrap, with an independent index construction.
    q = saved[saved.variable.eq("rate") & saved.horizon.eq(4)].set_index("target")
    calendar = pd.period_range("2008Q4", "2026Q3", freq="Q").astype(str)
    assert q.index.tolist() == calendar.tolist() and len(q) == 72
    rng = np.random.default_rng(20261203)
    starts = rng.integers(0, len(q), size=(int(np.ceil(len(q)/4)), 1000))
    draw_index = ((starts.T[:, :, None]+np.arange(4)) % len(q)).reshape(1000, -1)[:, :len(q)]
    uncertainty_error = 0.0
    for name, item in summary["primary_uncertainty"]["contrasts"].items():
        a, b = name.split("_minus_")
        differences = np.square(q[a]-q.observed)-np.square(q[b]-q.observed)
        differences = differences.to_numpy()
        values = np.r_[np.mean(differences), np.quantile(differences[draw_index].mean(axis=1), [.025, .975])]
        uncertainty_error = max(uncertainty_error, float(np.max(abs(values-np.r_[item["mse_difference"], item["ci95"]]))))
    assert uncertainty_error < 1e-12

    # Behavioral check of the actual selector, separate from the independent reconstruction.
    from eolie.forecast_diagnosis import select_specifications

    altered = data.copy()
    altered.loc["2008Q1":, list(VARIABLES)] = 1e6
    original_selected, original_scores = select_specifications(data)
    altered_selected, altered_scores = select_specifications(altered)
    assert original_selected == altered_selected
    pd.testing.assert_frame_equal(original_scores, altered_scores)

    hash_matches = {name: hashlib.sha256((root/name).read_bytes()).hexdigest() == digest
                    for name, digest in summary["sha256"].items()}
    assert all(hash_matches.values())
    report = {
        "status": "passed",
        "method": "Independent scalar Kalman recursion with Joseph covariance updates, separate endpoint and score loops; shared structural model solver only. Actual selector additionally challenged with post-2007 values replaced by one million.",
        "assessment_rows": len(saved), "development_candidates": len(development),
        "development_rate_h4_targets_per_candidate": 45, "metric_rows": len(metrics),
        "max_forecast_error_pp": maximum_prediction_error,
        "max_development_mse_error": development_error,
        "max_metric_error": metric_error,
        "max_bootstrap_statistic_error": uncertainty_error,
        "max_observed_target_error": maximum_observed_error,
        "max_persistence_error": maximum_persistence_error,
        "max_fixed_mean_error": mean_error,
        "max_future_invariance_error": maximum_future_invariance_error,
        "actual_selector_post2007_invariance": True,
        "selected": winners,
        "policy_selected_development_inflation_mse_ratio_to_source": inflation_development_ratio,
        "missing_target_rows": missing_rows,
        "one_year_first_target": "2008Q4", "one_year_last_target": "2026Q3",
        "one_year_rate_target_count": 72,
        "source_provenance_hashes_match": hash_matches,
        "hashes": {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in (
            "scripts/audit_forecast_diagnosis.py", "src/eolie/model.py",
            "src/eolie/forecast_diagnosis.py", "docs/eolie_forecast_diagnosis_protocol.md",
            "results/eolie_forecast_diagnosis_predictions.csv",
            "results/eolie_forecast_diagnosis_development.csv",
            "results/eolie_forecast_diagnosis_metrics.csv")},
    }
    (root / "results/eolie_forecast_diagnosis_audit.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    result = audit(args.root.resolve())
    print(json.dumps({k: v for k, v in result.items() if k.startswith("max_") or k == "status"}, indent=2))
