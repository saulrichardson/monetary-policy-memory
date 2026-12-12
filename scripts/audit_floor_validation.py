"""Independently audit the historical floor-projection experiment.

Run after ``python -m eolie.floor_validation``. This script reads retained
observations, forecasts and scores; it writes only a new audit JSON. Forecast
endpoints and simple baselines are reconstructed independently, using a
separate Kalman recursion and matrix powers rather than the evaluator's
filter/forecast functions. Selected nonlinear paths are checked directly
against the economic equations. The evaluator is called only for a separate
future-data perturbation test, not to reconstruct its numerical scores.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from eolie.floor_forecast import forecast_from_origin, solve_from_state  # noqa: E402
from eolie.floor_validation import predictions  # noqa: E402
from eolie.model import Array, Solution, coefficients, solve  # noqa: E402

METHODS = ("linear", "clipped", "floor", "persistence", "mean_forecast")
VARIABLES = ("inflation", "rate")
TOLERANCE = 1e-8


def require(condition: bool, message: str) -> None:
    """Fail explicitly when an independently checked invariant does not hold."""
    if not condition:
        raise ValueError(message)


def maximum_error(left: Array, right: Array) -> float:
    """Compare finite values and insist that missing positions agree exactly."""
    left, right = np.asarray(left, dtype=float), np.asarray(right, dtype=float)
    require(left.shape == right.shape, "Comparison shape mismatch")
    require(bool(np.array_equal(np.isfinite(left), np.isfinite(right))), "Missing-value mismatch")
    valid = np.isfinite(left)
    return float(np.max(abs(left[valid] - right[valid]))) if valid.any() else 0.0


def independent_posterior(solution: Solution, sample: Array, mean: Array) -> Array:
    """Condition a stationary Gaussian prior through the final observed quarter.

    This covariance-subtraction recursion is separate from the production
    filter and uses no values outside the supplied historical sample.
    """
    state = np.zeros(len(solution.state_names))
    covariance = solution.cov.copy()
    loading = 400 * solution.H[[0, 2]]
    innovation = solution.B @ solution.B.T
    for quarter in range(len(sample)):
        observation = np.asarray(sample[quarter], dtype=float)
        available = np.isfinite(observation)
        if available.any():
            C = loading[available]
            S = C @ covariance @ C.T
            K = np.linalg.solve(S, C @ covariance).T
            state = state + K @ (observation[available] - mean[available] - C @ state)
            covariance = covariance - K @ C @ covariance
            covariance = (covariance + covariance.T) / 2
        if quarter + 1 < len(sample):
            state = solution.T @ state
            covariance = solution.T @ covariance @ solution.T.T + innovation
    return state


def origin_inputs(
    frame: pd.DataFrame, solution: Solution, origin: str, mean_mode: str
) -> tuple[Array, Array, Array]:
    """Construct the prescribed 80-quarter information set independently."""
    period = cast(pd.Period, pd.Period(origin, freq="Q"))
    sample = frame.loc[period - 79 : period, list(VARIABLES)].to_numpy(dtype=float)
    require(len(sample) == 80, "Origin does not have 80 calendar quarters")
    if mean_mode == "frozen":
        training = frame.loc["1984Q1":"2007Q4", list(VARIABLES)].to_numpy(dtype=float)
        require(training.shape == (96, 2), "Training window mismatch")
        mean = training.mean(axis=0)
    else:
        require(mean_mode == "rolling", "Unknown centering specification")
        mean = np.nanmean(sample, axis=0)
    return independent_posterior(solution, sample, mean), mean, sample


def audit_predictions(
    frame: pd.DataFrame, saved: pd.DataFrame, solution: Solution
) -> dict[str, Any]:
    """Reconstruct every saved linear endpoint, offset, target and simple baseline."""
    largest = 0.0
    inherited_error = 0.0
    origin_count = 0
    loading = 400 * solution.H[[0, 2]]
    for key, group in saved.groupby(["origin", "mean_mode"], sort=True):
        origin, mode = cast(tuple[str, str], key)
        origin_period = cast(pd.Period, pd.Period(origin, freq="Q"))
        state, mean, sample = origin_inputs(frame, solution, str(origin), str(mode))
        inherited = solution.T @ state
        actual = float(sample[-1, 1])
        inherited_error = max(inherited_error, abs(mean[1] + 400 * inherited[3] - actual))
        initial = inherited.copy()
        initial[3] = (actual - mean[1]) / 400
        origin_count += 1
        for row in group.to_dict(orient="records"):
            ahead = int(row["horizon"])
            require(pd.Period(row["target"]) == origin_period + ahead, "Forecast timing mismatch")
            require(row["window_start"] == str(origin_period - 79), "Filter start mismatch")
            require(row["window_end"] == origin, "Filter includes a future observation")
            require(int(row["window_quarters"]) == 80, "Filter window length mismatch")
            j = VARIABLES.index(row["variable"])
            linear = mean[j] + loading[j] @ np.linalg.matrix_power(solution.T, ahead - 1) @ initial
            clipped = max(linear, row["observed_floor"]) if j == 1 else linear
            observed = float(frame.loc[pd.Period(row["target"]), row["variable"]])
            available = np.flatnonzero(np.isfinite(sample[:, j]))
            latest = int(available[-1])
            expected = np.array([linear, clipped, observed, sample[latest, j], mean[j], *mean])
            retained = np.array(
                [
                    row["linear"],
                    row["clipped"],
                    row["observed"],
                    row["persistence"],
                    row["mean_forecast"],
                    row["inflation_offset"],
                    row["rate_offset"],
                ]
            )
            largest = max(largest, maximum_error(expected, retained))
            require(int(row["persistence_age"]) == 79 - latest, "Persistence age mismatch")
    require(largest < TOLERANCE, "Independent forecast/baseline reconstruction failed")
    require(inherited_error < TOLERANCE, "Filtered origin rate does not match actual inheritance")
    return {
        "prediction_rows_checked": len(saved),
        "distinct_origin_center_pairs": origin_count,
        "maximum_endpoint_offset_baseline_error_pp": largest,
        "maximum_inherited_actual_rate_error_pp": inherited_error,
    }


def audit_scores(saved: pd.DataFrame, metrics: pd.DataFrame) -> dict[str, Any]:
    """Recalculate all complete-case and full-method scores without score helpers."""
    largest = 0.0
    counts = 0
    for row in metrics.to_dict(orient="records"):
        group = saved[
            (saved.mean_mode == row["mean_mode"])
            & (saved.observed_floor == row["observed_floor"])
            & (saved.variable == row["variable"])
            & (saved.horizon == row["horizon"])
        ]
        group = (
            group[group.low_rate_episode]
            if row["period"] == "pooled_low_rate"
            else group[group.period == row["period"]]
        )
        outcome = group.observed.to_numpy(dtype=float)
        errors = group[list(METHODS)].to_numpy(dtype=float) - outcome[:, None]
        paired = np.isfinite(errors).all(axis=1)
        require(int(paired.sum()) == row["n_paired"], "Paired target count mismatch")
        require(int(np.isfinite(outcome).sum()) == row["n_observed"], "Observed count mismatch")
        require(len(group) == row["calendar_quarters"], "Calendar-quarter count mismatch")
        failed = np.isfinite(outcome) & ~np.isfinite(errors[:, METHODS.index("floor")])
        require(int(failed.sum()) == row["failed_floor_targets"], "Failure count mismatch")
        counts += 4
        for j, method in enumerate(METHODS):
            full = errors[np.isfinite(errors[:, j]), j]
            require(len(full) == row[f"{method}_n_full"], "Full-method target count mismatch")
            counts += 1
            for suffix, values in [("", errors[paired, j]), ("_full", full)]:
                stats = (
                    np.array(
                        [
                            np.sqrt(np.mean(values**2)),
                            np.mean(abs(values)),
                            np.mean(values),
                        ]
                    )
                    if len(values)
                    else np.full(3, np.nan)
                )
                retained = np.array(
                    [row[f"{method}{suffix}_{stat}"] for stat in ("rmse", "mae", "bias")]
                )
                largest = max(largest, maximum_error(stats, retained))
            if method != "floor":
                difference = (
                    float(np.mean(errors[paired, 2] ** 2 - errors[paired, j] ** 2))
                    if paired.any()
                    else np.nan
                )
                largest = max(
                    largest,
                    maximum_error(
                        np.array([difference]),
                        np.array([row[f"mse_difference_vs_{method}"]]),
                    ),
                )
    require(largest < TOLERANCE, "Independent score reconstruction failed")
    return {
        "metric_rows_checked": len(metrics),
        "count_checks": counts,
        "maximum_score_error": largest,
    }


def audit_activation(
    frame: pd.DataFrame, saved: pd.DataFrame, diagnostics: pd.DataFrame, solution: Solution
) -> dict[str, Any]:
    """Independently show when the free rate path can activate the lower bound.

    A free path that stays above the bound already satisfies the constrained
    rule. Checking its full 160-quarter path and 2,000-quarter continuation
    distinguishes an inactive constraint from a mistaken forecast mask.
    """
    records: list[dict[str, Any]] = []
    loading = 400 * solution.H[2]
    for key, group in diagnostics.groupby(["origin", "mean_mode"], sort=True):
        origin, mode = cast(tuple[str, str], key)
        state, mean, sample = origin_inputs(frame, solution, origin, mode)
        future_state = solution.T @ state
        future_state[3] = (sample[-1, 1] - mean[1]) / 400
        rate = np.empty(2160)
        for quarter in range(len(rate)):
            rate[quarter] = mean[1] + loading @ future_state
            future_state = solution.T @ future_state
        for row in group.to_dict(orient="records"):
            violates = bool(np.any(rate < row["observed_floor"] - TOLERANCE))
            if row["solver_status"] == "converged":
                require(violates == bool(row["binding_any"]), "Free-path activation disagrees")
            records.append(
                {
                    "origin": origin,
                    "mean_mode": mode,
                    "observed_floor": row["observed_floor"],
                    "minimum_free_rate_160q_pp": float(rate[:160].min()),
                    "minimum_free_rate_2160q_pp": float(rate.min()),
                    "free_path_violates_floor": violates,
                    "retained_binding_any": bool(row["binding_any"]),
                }
            )
    primary = [
        row for row in records if row["mean_mode"] == "frozen" and row["observed_floor"] == 0
    ]
    chosen = saved[(saved.mean_mode == "frozen") & (saved.observed_floor == 0)]
    discrepancy = maximum_error(chosen.linear.to_numpy(), chosen.floor.to_numpy())
    primary_violations = sum(row["free_path_violates_floor"] for row in primary)
    require(primary_violations == 0, "Primary no-activation result is not reproduced")
    require(discrepancy < TOLERANCE, "An inactive primary floor changes endpoint forecasts")
    return {
        "activation_records_checked": len(records),
        "primary_origins": len(primary),
        "primary_independent_free_path_violations": primary_violations,
        "primary_minimum_free_rate_2160q_pp": min(
            row["minimum_free_rate_2160q_pp"] for row in primary
        ),
        "primary_maximum_floor_linear_endpoint_difference_pp": discrepancy,
        "activation_records": records,
    }


def audit_equations(
    frame: pd.DataFrame, saved: pd.DataFrame, diagnostics: pd.DataFrame, solution: Solution
) -> dict[str, Any]:
    """Check historical paths using written economic equations and terminal graph."""
    c, p, rule = coefficients(solution.params), solution.params, solution.policy
    selected = diagnostics.sort_values("binding_quarters", ascending=False).head(4)
    for origin in ("2009Q1", "2011Q3", "2020Q2", "2025Q4"):
        candidate = diagnostics[(diagnostics.origin == origin) & (diagnostics.observed_floor == 0)]
        selected = pd.concat([selected, candidate.head(1)], ignore_index=True)
    selected = selected.drop_duplicates(["origin", "mean_mode", "observed_floor"])
    checked = []
    maximum = 0.0
    for row in selected.to_dict(orient="records"):
        state, mean, sample = origin_inputs(frame, solution, row["origin"], row["mean_mode"])
        bundle = forecast_from_origin(
            solution,
            state,
            mean,
            float(sample[-1, 1]),
            observed_floor=row["observed_floor"],
        )
        require(
            bundle.status == row["main_solver_status"], "Selected solve status is not reproducible"
        )
        expected_floor = (row["observed_floor"] - mean[1]) / 400
        require(
            abs(bundle.constrained.floor - expected_floor) < 1e-14, "Physical-floor map mismatch"
        )
        if bundle.status != "converged":
            checked.append({"origin": row["origin"], "status": bundle.status})
            continue
        path = bundle.constrained
        pi, x, rate = path.outcomes.T
        shocks = path.states[:, :3]
        following_state = np.array(
            [
                p.rho_z * shocks[-1, 0],
                p.rho_g * shocks[-1, 1],
                p.rho_m * shocks[-1, 2],
                rate[-1],
            ]
        )
        terminal = solution.H @ following_state
        pi_next = np.r_[pi[1:], terminal[0]]
        x_next = np.r_[x[1:], terminal[1]]
        natural = c["natural_rate_z"] * shocks[:, 0] + c["natural_rate_g"] * shocks[:, 1]
        demand = c["a"] * (x - x_next) + rate - pi_next - natural
        pricing = pi - p.beta * pi_next - c["kappa"] * x - c["markup_loading"] * shocks[:, 2]
        desired = rule.rho * path.states[:, 3] + (1 - rule.rho) * (
            rule.phi_pi * pi + rule.phi_x * x
        )
        errors = [
            np.max(abs(demand)),
            np.max(abs(pricing)),
            np.max(abs(rate - np.maximum(expected_floor, desired))),
            np.max(abs(path.states[1:, 3] - rate[:-1])),
            np.max(abs(shocks[1:] - shocks[:-1] * [p.rho_z, p.rho_g, p.rho_m])),
            np.max(abs(path.states[0] - bundle.initial_state)),
        ]
        residual = float(max(errors))
        maximum = max(maximum, residual)
        require(
            float(bundle.floor[:, 1].min()) >= row["observed_floor"] - TOLERANCE,
            "Observed constrained rate violates physical bound",
        )
        retained = saved[
            (saved.origin == row["origin"])
            & (saved.mean_mode == row["mean_mode"])
            & (saved.observed_floor == row["observed_floor"])
        ]
        reproduction = 0.0
        for forecast in retained.to_dict(orient="records"):
            if np.isfinite(forecast["floor"]):
                reproduction = max(
                    reproduction,
                    abs(
                        forecast["floor"]
                        - bundle.floor[
                            int(forecast["horizon"]) - 1, VARIABLES.index(forecast["variable"])
                        ]
                    ),
                )
        require(reproduction < TOLERANCE, "Historical floor endpoint is not reproducible")
        checked.append(
            {
                "origin": row["origin"],
                "mean_mode": row["mean_mode"],
                "observed_floor": row["observed_floor"],
                "status": bundle.status,
                "binding_quarters": int(path.binding.sum()),
                "direct_equation_max_residual": residual,
                "endpoint_reproduction_error_pp": reproduction,
            }
        )
    require(maximum < TOLERANCE, "Direct economic-equation audit failed")
    return {"selected_origins": checked, "maximum_direct_equation_residual": maximum}


def audit_information(frame: pd.DataFrame, solution: Solution) -> dict[str, Any]:
    """Perturb future outcomes while preserving all information at earlier origins."""
    errors = []
    for origin, mode, bound in [
        ("2008Q3", "frozen", 0.0),
        ("2011Q3", "rolling", 0.125),
        ("2020Q2", "frozen", 0.0),
        ("2025Q4", "rolling", 0.0),
    ]:
        period = cast(pd.Period, pd.Period(origin, freq="Q"))
        target = str(period + 1)
        windows = (("audit", target, target, True),)
        altered = frame.copy()
        future = altered.index > period
        altered.loc[future, list(VARIABLES)] += np.array([71.0, -19.0])
        original, _ = predictions(
            frame,
            solution,
            mean_mode=mode,
            observed_floor=bound,
            windows=windows,
        )
        changed, _ = predictions(
            altered,
            solution,
            mean_mode=mode,
            observed_floor=bound,
            windows=windows,
        )
        columns = [*METHODS, "inflation_offset", "rate_offset", "observed_origin_rate"]
        difference = maximum_error(original[columns].to_numpy(), changed[columns].to_numpy())
        require(difference < TOLERANCE, "Future observations change an origin-only forecast")
        errors.append(
            {
                "latest_origin": origin,
                "mean_mode": mode,
                "maximum_future_perturbation_error_pp": difference,
            }
        )
    # Removing the floor must recover the independent linear continuation even
    # with nonzero inherited rate, rather than only for surprise-shock histories.
    arbitrary = np.array([0.02, -0.15, 0.08, -0.01])
    free = solve_from_state(solution, arbitrary, -np.inf, horizon=40)
    direct = np.stack(
        [solution.H @ np.linalg.matrix_power(solution.T, k) @ arbitrary for k in range(40)]
    )
    recovery = maximum_error(free.outcomes, direct)
    require(
        free.status == "converged" and recovery < TOLERANCE,
        "Arbitrary-history linear recovery failed",
    )
    return {"future_perturbation_checks": errors, "unconstrained_recovery_error": recovery}


def audit(root: Path) -> dict[str, Any]:
    """Read final artifacts and write reproducible independent audit evidence."""
    names = [
        "results/eolie_floor_validation_predictions.csv",
        "results/eolie_floor_validation_metrics.csv",
        "results/eolie_floor_validation_diagnostics.csv",
        "results/eolie_validation_observations.csv",
        "docs/eolie_floor_validation_protocol.md",
        "src/eolie/model.py",
        "src/eolie/floor.py",
        "src/eolie/floor_forecast.py",
        "src/eolie/floor_validation.py",
        "src/eolie_validation.py",
    ]
    paths = [root / name for name in names]
    saved, metrics, diagnostics = [pd.read_csv(path) for path in paths[:3]]
    frame = pd.read_csv(paths[3], index_col="quarter")
    frame.index = pd.PeriodIndex(frame.index, freq="Q")
    solution = solve()
    report = {
        "passed": True,
        "numerical_tolerance": TOLERANCE,
        **audit_predictions(frame, saved, solution),
        **audit_scores(saved, metrics),
        **audit_activation(frame, saved, diagnostics, solution),
        **audit_equations(frame, saved, diagnostics, solution),
        **audit_information(frame, solution),
        "input_sha256": {
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in paths
        },
        "audit_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    (root / "results/eolie_floor_validation_review.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    return report


def main() -> None:
    """Run against a project directory after its final forecast artifacts exist."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT)
    args = parser.parse_args()
    report = audit(args.root.resolve())
    print(
        json.dumps(
            {
                key: report[key]
                for key in [
                    "passed",
                    "prediction_rows_checked",
                    "metric_rows_checked",
                    "maximum_endpoint_offset_baseline_error_pp",
                    "maximum_score_error",
                    "maximum_direct_equation_residual",
                    "unconstrained_recovery_error",
                ]
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
