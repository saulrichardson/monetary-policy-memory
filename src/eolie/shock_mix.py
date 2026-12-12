"""Training-only shock-composition estimation and policy sensitivity.

Structural coefficients, persistence and the historical policy remain fixed.
The only fitted dynamic quantities are three innovation standard deviations.
This deliberately small extension connects the shock-accounting mechanism to
the observations without treating a counterfactual optimized rule as history.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.linalg import solve_discrete_lyapunov
from scipy.optimize import brentq, minimize, minimize_scalar
from scipy.stats import chi2

from eolie.history import read_observations
from eolie.model import Array, Params, Solution, covariance_by_shock, moments, solve

SHOCKS = ("productivity", "spending", "markup")
VARIABLES = ("inflation", "rate")
SEED = 20261207
BOUNDS = (-8.0, 4.0)
PERIODS = (
    ("2008-15", "2008Q1", "2015Q4"),
    ("2016-19", "2016Q1", "2019Q4"),
    ("2020-22Q2", "2020Q1", "2022Q2"),
    ("2022Q3-26", "2022Q3", "2026Q3"),
    ("all_after_training", "2008Q1", "2026Q3"),
)


@dataclass
class MixLikelihood:
    """Exact stationary Gaussian likelihood conditional on fixed means.

    Equilibrium transitions do not depend on innovation standard deviations.
    Separate Lyapunov covariances therefore permit exact reweighting without
    repeatedly resolving the equilibrium. Missing values retain calendar time.
    """

    solution: Solution
    values: Array
    mean: Array

    def __post_init__(self) -> None:
        self.loading = 400.0 * self.solution.H[[0, 2]]
        self.process_components = np.asarray(
            [np.outer(self.solution.B[:, j], self.solution.B[:, j]) for j in range(3)]
        )
        self.covariance_components = np.asarray(
            [solve_discrete_lyapunov(self.solution.T, q) for q in self.process_components]
        )

    def covariance(self, logs: Array) -> tuple[Array, Array]:
        """Return stationary covariance and innovation covariance."""
        scales = np.exp(2 * np.asarray(logs))
        return (
            np.einsum("j,jab->ab", scales, self.covariance_components),
            np.einsum("j,jab->ab", scales, self.process_components),
        )

    def filter(self, logs: Array, keep: bool = False) -> tuple[float, list[Array]]:
        """Evaluate likelihood and optionally retain origin-only posterior states."""
        covariance, process = self.covariance(logs)
        transition = self.solution.T
        state = np.zeros(len(transition))
        nll = 0.0
        history: list[Array] = []
        for value in self.values:
            present = np.isfinite(value)
            if present.any():
                c = self.loading[present]
                error = value[present] - self.mean[present] - c @ state
                variance = c @ covariance @ c.T
                sign, logdet = np.linalg.slogdet(variance)
                if sign <= 0 or not np.isfinite(logdet):
                    return 1e50, []
                inverse = np.linalg.inv(variance)
                nll += 0.5 * (len(error) * np.log(2 * np.pi) + logdet + error @ inverse @ error)
                gain = covariance @ c.T @ inverse
                state = state + gain @ error
                covariance = covariance - gain @ c @ covariance
                covariance = (covariance + covariance.T) / 2
            if keep:
                history.append(state.copy())
            state = transition @ state
            covariance = transition @ covariance @ transition.T + process
            covariance = (covariance + covariance.T) / 2
        return float(nll), history

    def nll(self, logs: Array) -> float:
        """Negative log likelihood for source-relative log standard deviations."""
        return self.filter(logs)[0]

    def fit(self, starts: list[Array] | None = None) -> dict[str, Any]:
        """Fit three positive scales, retaining each optimizer outcome."""
        if starts is None:
            starts = [np.zeros(3), np.array([-2.0, -1.0, -1.0]), np.array([1.0, -2.0, 0.0])]
        candidates: list[dict[str, Any]] = []
        for initial in starts:
            result = minimize(
                self.nll,
                initial,
                method="L-BFGS-B",
                bounds=[BOUNDS] * 3,
                options={"ftol": 1e-11, "gtol": 1e-6, "maxiter": 500},
            )
            candidates.append(
                {
                    "logs": result.x.tolist(),
                    "nll": float(result.fun),
                    "success": bool(result.success),
                    "message": str(result.message),
                    "at_boundary": bool(
                        np.any(result.x < BOUNDS[0] + 0.01) or np.any(result.x > BOUNDS[1] - 0.01)
                    ),
                }
            )
        selected = min((v for v in candidates if v["success"]), key=lambda v: v["nll"])
        common = minimize_scalar(
            lambda x: self.nll(np.repeat(x, 3)),
            bounds=BOUNDS,
            method="bounded",
            options={"xatol": 1e-10},
        )
        return {
            **selected,
            "sd_multipliers": np.exp(selected["logs"]).tolist(),
            "common_sd_multiplier": float(np.exp(common.x)),
            "common_nll": float(common.fun),
            "likelihood_ratio_vs_common": 2 * (float(common.fun) - selected["nll"]),
            "asymptotic_pvalue_vs_common": float(chi2.sf(2 * (common.fun - selected["nll"]), 2)),
            "aic_difference_mix_minus_common": float(2 * (selected["nll"] - common.fun) + 4),
            "starts": candidates,
        }


def params_from_logs(logs: Array, source: Params = Params()) -> Params:
    """Apply source-relative innovation scales without changing dynamics."""
    scales = np.exp(logs)
    return replace(
        source,
        sd_z=source.sd_z * scales[0],
        sd_g=source.sd_g * scales[1],
        sd_m=source.sd_m * scales[2],
    )


def identification(likelihood: MixLikelihood, fitted: dict[str, Any]) -> dict[str, Any]:
    """Check local moment rank, likelihood curvature, and profile intervals.

    Profile intervals condition on the means, source persistence, and policy.
    They are asymptotic diagnostics, not unconditional structural confidence.
    """
    center = np.asarray(fitted["logs"])
    step = 0.002
    hessian = np.empty((3, 3))
    for j in range(3):
        for k in range(3):
            a, b = np.eye(3)[j] * step, np.eye(3)[k] * step
            hessian[j, k] = (
                likelihood.nll(center + a + b)
                - likelihood.nll(center + a - b)
                - likelihood.nll(center - a + b)
                + likelihood.nll(center - a - b)
            ) / (4 * step**2)
    eigenvalues = np.linalg.eigvalsh(hessian)
    columns = []
    for cov in likelihood.covariance_components:
        columns.append(
            np.concatenate(
                [
                    (
                        likelihood.loading
                        @ np.linalg.matrix_power(likelihood.solution.T, lag)
                        @ cov
                        @ likelihood.loading.T
                    ).ravel()
                    for lag in (0, 1, 4)
                ]
            )
        )
    jacobian = np.asarray(columns).T
    jacobian /= np.maximum(np.linalg.norm(jacobian, axis=0), 1e-14)
    singular = np.linalg.svd(jacobian, compute_uv=False)
    cutoff = float(chi2.ppf(0.95, 1) / 2)
    profiles = []
    for j, shock in enumerate(SHOCKS):
        other = [k for k in range(3) if k != j]

        def profile(value: float) -> tuple[float, Array]:
            def objective(z: Array) -> float:
                logs = center.copy()
                logs[j], logs[other] = value, z
                return likelihood.nll(logs)

            answer = minimize(
                objective,
                center[other],
                method="L-BFGS-B",
                bounds=[BOUNDS] * 2,
                options={"ftol": 1e-11, "gtol": 1e-6},
            )
            logs = center.copy()
            logs[j], logs[other] = value, answer.x
            return float(answer.fun), logs

        edges = []
        for direction in (-1, 1):
            boundary = BOUNDS[0] if direction < 0 else BOUNDS[1]
            if profile(boundary)[0] - fitted["nll"] < cutoff:
                edge = boundary
                bounded = False
            else:
                edge = brentq(
                    lambda x: profile(x)[0] - fitted["nll"] - cutoff,
                    min(boundary, center[j]),
                    max(boundary, center[j]),
                    xtol=2e-5,
                )
                bounded = True
            value, logs = profile(edge)
            edges.append(
                {
                    "log_scale": float(edge),
                    "sd_multiplier": float(np.exp(edge)),
                    "logs": logs.tolist(),
                    "nll": value,
                    "bounded": bounded,
                }
            )
        profiles.append({"shock": shock, "lower": edges[0], "upper": edges[1]})
    return {
        "normalized_moment_jacobian_rank": int(np.linalg.matrix_rank(jacobian)),
        "normalized_moment_jacobian_singular_values": singular.tolist(),
        "normalized_moment_jacobian_condition": float(singular[0] / singular[-1]),
        "log_scale_hessian": hessian.tolist(),
        "log_scale_hessian_eigenvalues": eigenvalues.tolist(),
        "profile_cutoff_loglik": cutoff,
        "profiles": profiles,
        "interpretation": "Conditional local identification; fixed means, persistence, policy and structure. Positive rank and curvature do not identify omitted structural mechanisms.",
    }


def simulate(solution: Solution, mean: Array, n: int, rng: np.random.Generator) -> Array:
    """Draw a stationary synthetic sample with known shock composition."""
    eigenvalues, vectors = np.linalg.eigh(solution.cov)
    state = vectors @ (np.sqrt(np.maximum(eigenvalues, 0)) * rng.normal(size=len(eigenvalues)))
    loading = 400.0 * solution.H[[0, 2]]
    data = []
    for _ in range(n):
        data.append(mean + loading @ state)
        state = solution.T @ state + solution.B @ rng.normal(size=3)
    return np.asarray(data)


def recovery(fitted: dict[str, Any], mean: Array, draws: int = 60) -> tuple[pd.DataFrame, dict]:
    """Refit samples with known parameters, including sample-mean estimation."""
    rng = np.random.default_rng(SEED)
    source = solve()
    truth = np.asarray(fitted["logs"])
    generating = solve(params_from_logs(truth))
    rows = []
    for n, repeats in ((96, draws), (2000, 5)):
        for draw in range(repeats):
            values = simulate(generating, mean, n, rng)
            fit = MixLikelihood(source, values, values.mean(axis=0)).fit([truth])
            rows.append(
                {
                    "n": n,
                    "draw": draw,
                    "success": fit["success"],
                    "at_boundary": fit["at_boundary"],
                    **{
                        f"{shock}_sd_multiplier": float(np.exp(fit["logs"][j]))
                        for j, shock in enumerate(SHOCKS)
                    },
                }
            )
    frame = pd.DataFrame(rows)
    short = frame[frame.n == 96]
    summary = {
        "seed": SEED,
        "draws_training_length": draws,
        "draws_long_sample": 5,
        "truth_sd_multipliers": np.exp(truth).tolist(),
        "training_length_boundary_fraction": float(short.at_boundary.mean()),
        "training_length_medians": {s: float(short[f"{s}_sd_multiplier"].median()) for s in SHOCKS},
        "training_length_95percent_range": {
            s: short[f"{s}_sd_multiplier"].quantile([0.025, 0.975]).tolist() for s in SHOCKS
        },
        "long_sample_medians": {
            s: float(frame.loc[frame.n == 2000, f"{s}_sd_multiplier"].median()) for s in SHOCKS
        },
        "note": "Synthetic recovery under the maintained model; this verifies estimation behavior, not empirical truth. Means are reestimated in every draw.",
    }
    return frame, summary


def heldout(frame: pd.DataFrame, mean: Array, logs: Array, common: float) -> pd.DataFrame:
    """Paired endpoint forecasts after fitting, with identical origin information."""
    source = solve()
    data = frame[list(VARIABLES)].to_numpy()
    records = []
    for t in range(79, len(frame) - 1):
        origin = frame.index[t]
        if origin < pd.Period("2007Q4"):
            continue
        sample = data[t - 79 : t + 1]
        likelihood = MixLikelihood(source, sample, mean)
        _, mix_states = likelihood.filter(logs, True)
        _, fixed_states = likelihood.filter(np.repeat(np.log(common), 3), True)
        for horizon in (1, 4):
            if t + horizon >= len(frame):
                continue
            future = np.linalg.matrix_power(source.T, horizon)
            fitted_prediction = mean + likelihood.loading @ future @ mix_states[-1]
            source_prediction = mean + likelihood.loading @ future @ fixed_states[-1]
            for j, variable in enumerate(VARIABLES):
                present = np.flatnonzero(np.isfinite(sample[:, j]))
                if not len(present):
                    continue
                records.append(
                    {
                        "origin": str(origin),
                        "target": str(frame.index[t + horizon]),
                        "horizon": horizon,
                        "variable": variable,
                        "observed": data[t + horizon, j],
                        "estimated_mix": fitted_prediction[j],
                        "source_mix": source_prediction[j],
                        "persistence": sample[present[-1], j],
                        "training_mean": mean[j],
                    }
                )
    return pd.DataFrame(records)


def score(predictions: pd.DataFrame) -> pd.DataFrame:
    """Report every method on common finite target masks and uncertainty."""
    rng = np.random.default_rng(SEED + 1)
    dates = pd.PeriodIndex(predictions.target, freq="Q")
    rows = []
    for period, start, end in PERIODS:
        subset = predictions[(dates >= pd.Period(start)) & (dates <= pd.Period(end))]
        for (variable, horizon), group in subset.groupby(["variable", "horizon"]):
            group = group.set_index("target")
            calendar = pd.period_range(group.index.min(), group.index.max(), freq="Q").astype(str)
            group = group.reindex(calendar)
            methods = ["estimated_mix", "source_mix", "persistence", "training_mean"]
            errors = group[methods].sub(group.observed, axis=0).to_numpy()
            available = np.isfinite(errors).all(axis=1)
            mse = np.mean(errors[available] ** 2, axis=0)
            contrast = errors[:, 0] ** 2 - errors[:, 1] ** 2
            replicates = []
            for _ in range(1000):
                starts = rng.integers(0, len(group), size=int(np.ceil(len(group) / 4)))
                selected = np.concatenate([(s + np.arange(4)) % len(group) for s in starts])[
                    : len(group)
                ]
                replicates.append(np.nanmean(contrast[selected]))
            interval = np.nanquantile(replicates, [0.025, 0.975])
            rows.append(
                {
                    "period": period,
                    "variable": variable,
                    "horizon": int(horizon),
                    "n": int(available.sum()),
                    "calendar_quarters": len(group),
                    **{
                        f"{method}_rmse": float(np.sqrt(mse[k])) for k, method in enumerate(methods)
                    },
                    "mix_minus_source_mse": float(mse[0] - mse[1]),
                    "mix_minus_source_mse_ci_lower": float(interval[0]),
                    "mix_minus_source_mse_ci_upper": float(interval[1]),
                }
            )
    return pd.DataFrame(rows)


def make_figures(root: Path, fit: dict, identified: dict, scores: pd.DataFrame) -> None:
    """Show uncertainty in composition and genuine held-out gains or losses."""
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    values = np.asarray(fit["sd_multipliers"])
    lows = np.array([v["lower"]["sd_multiplier"] for v in identified["profiles"]])
    highs = np.array([v["upper"]["sd_multiplier"] for v in identified["profiles"]])
    axes[0].errorbar(
        np.arange(3),
        values,
        yerr=np.vstack([values - lows, highs - values]),
        fmt="o",
        color="#087e8b",
        capsize=4,
    )
    axes[0].axhline(fit["common_sd_multiplier"], color="#c98738", ls="--", label="Common scale")
    axes[0].set_xticks(np.arange(3), SHOCKS)
    axes[0].set_ylabel("Innovation SD / published SD")
    axes[0].set_title("Training-only fit and 95% profile intervals")
    axes[0].legend(frameon=False)
    pooled = scores[scores.period == "all_after_training"]
    x = np.arange(len(pooled))
    for offset, method, label, color in [
        (-0.27, "estimated_mix", "Estimated mix", "#087e8b"),
        (-0.09, "source_mix", "Published mix", "#24465b"),
        (0.09, "persistence", "Persistence", "#c98738"),
        (0.27, "training_mean", "Training mean", "#88749d"),
    ]:
        axes[1].bar(x + offset, pooled[method + "_rmse"], width=0.18, label=label, color=color)
    axes[1].set_xticks(x, [f"{r.variable}\n{r.horizon} quarter" for r in pooled.itertuples()])
    axes[1].set_ylabel("RMSE, annualized log pp")
    axes[1].set_title("Held-out targets, 2008-2026")
    axes[1].legend(frameon=False, fontsize=8)
    for suffix in ("pdf", "png"):
        fig.savefig(root / "figures" / f"eolie_shock_mix_empirical.{suffix}", dpi=170)
    plt.close(fig)


def empirical_run(root: Path, draws: int = 40) -> dict:
    """Fit once on 1984-2007, audit identification, and evaluate future targets."""
    frame = read_observations(root)
    sample = frame.loc["1984Q1":"2007Q4", list(VARIABLES)].to_numpy()
    mean = sample.mean(axis=0)
    likelihood = MixLikelihood(solve(), sample, mean)
    fitted = likelihood.fit()
    identified = identification(likelihood, fitted)
    synthetic, recovery_summary = recovery(fitted, mean, draws)
    predicted = heldout(frame, mean, np.asarray(fitted["logs"]), fitted["common_sd_multiplier"])
    scores = score(predicted)
    for name, data in [("recovery", synthetic), ("predictions", predicted), ("metrics", scores)]:
        data.to_csv(root / "results" / f"eolie_shock_mix_{name}.csv", index=False)
    report = {
        "protocol": "Source policy/structure/persistence fixed. Sample means and three shock SDs use 1984Q1-2007Q4 only. 80-quarter origin filters, frozen offsets, revised Dec1 2026 vintage. No subsequent observations enter fit.",
        "training_quarters": len(sample),
        "training_mean": mean.tolist(),
        "fit": fitted,
        "identification": identified,
        "synthetic_recovery": recovery_summary,
        "estimated_params": asdict(params_from_logs(np.asarray(fitted["logs"]))),
        "heldout_scores": scores.to_dict(orient="records"),
    }
    (root / "results/eolie_shock_mix_empirical.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    make_figures(root, fitted, identified, scores)
    return report


def scenario_parameters(report: dict) -> list[dict[str, Any]]:
    """Create declared scale and composition checks from the training-only fit.

    Composition normalization holds the published baseline policy's rate
    variance fixed, separating relative shock weights from overall scale.
    Profile endpoints are finite sensitivity points, not the entire region.
    """
    source = Params()
    source_rate = moments(solve())["rate_sd"]

    def entry(name: str, params: Params, category: str, normalize: bool) -> dict:
        normalization = 1.0
        if normalize:
            normalization = source_rate / moments(solve(params))["rate_sd"]
            params = replace(
                params,
                sd_z=params.sd_z * normalization,
                sd_g=params.sd_g * normalization,
                sd_m=params.sd_m * normalization,
            )
        return {
            "scenario": name,
            "category": category,
            "normalization": normalization,
            "params": asdict(params),
        }

    fit = params_from_logs(np.asarray(report["fit"]["logs"]))
    scenarios = [
        entry("published", source, "reference", False),
        entry("estimated_absolute", fit, "estimated_scale", False),
        entry("estimated_composition", fit, "empirical_composition", True),
    ]
    for profile in report["identification"]["profiles"]:
        for side in ("lower", "upper"):
            p = params_from_logs(np.asarray(profile[side]["logs"]))
            scenarios.append(
                entry(f"profile_{profile['shock']}_{side}", p, "empirical_composition", True)
            )
    for multiplier in (0.5, 2.0):
        p = replace(source, sd_g=source.sd_g * np.sqrt(multiplier))
        for normalize in (False, True):
            scenarios.append(
                entry(
                    f"spending_variance_{multiplier:g}_{'composition' if normalize else 'absolute'}",
                    p,
                    "spending_sensitivity",
                    normalize,
                )
            )
    return scenarios


def robust_fading(scenarios: list[dict], oracles: pd.DataFrame) -> dict:
    """Choose one feasible fading policy over a finite empirical mix menu.

    The envelope includes published composition and estimated composition
    profile points. Every comparison uses a mean information age at most 12
    quarters. This is a finite-scenario numerical minimax-regret design.
    """
    from eolie.memory_design import RATE_CAP, solve_design

    selected = [s for s in scenarios if s["category"] in ("reference", "empirical_composition")]
    labels = [s["scenario"] for s in selected]
    benchmark = np.array([oracles.loc[oracles.scenario == label, "loss"].min() for label in labels])
    scales = (
        np.array(
            [
                [s["params"][key] / getattr(Params(), key) for key in ("sd_z", "sd_g", "sd_m")]
                for s in selected
            ]
        )
        ** 2
    )

    @lru_cache(maxsize=30000)
    def evaluate(values: tuple[float, ...]) -> tuple[Array, Array] | None:
        try:
            solution = solve_design("geometric", values[0], values[1], values[2], decay=values[3])
            parts = covariance_by_shock(solution)
            variances = np.diagonal(parts, axis1=1, axis2=2) * np.array([400.0, 100.0, 400.0]) ** 2
            aggregate = scales @ variances
            return aggregate @ np.array([1.0, 1.0, 0.02]), np.sqrt(aggregate[:, 2])
        except (ValueError, np.linalg.LinAlgError):
            return None

    def constraints(z: Array) -> Array:
        result = evaluate(tuple(z[:4]))
        if result is None:
            return np.full(2 * len(labels), -1e5)
        losses, rates = result
        return np.r_[RATE_CAP - rates, z[4] - (losses / benchmark - 1)]

    starts = oracles[(oracles.kind == "geometric") & oracles.scenario.isin(labels)]
    candidates = []
    attempts = []
    for row in starts.itertuples():
        z = np.array([row.rho, row.k_pi, row.k_x, row.decay, 0.25])
        result = minimize(
            lambda v: v[4],
            z,
            method="SLSQP",
            bounds=[(0.0, 1.0), (0.0001, 8.0), (0.0, 1.2), (0.0, 12 / 13), (0.0, 5.0)],
            constraints=[{"type": "ineq", "fun": constraints}],
            options={"ftol": 1e-10, "maxiter": 300},
        )
        slack = constraints(result.x)
        attempts.append(
            {
                "success": bool(result.success),
                "message": str(result.message),
                "worst_regret": float(result.x[4]),
                "minimum_slack": float(slack.min()),
                "point": result.x.tolist(),
            }
        )
        if result.success and slack.min() > -2e-7:
            candidates.append(result.x)
    if not candidates:
        raise RuntimeError("No verified finite-menu robust fading rule")
    best = min(candidates, key=lambda z: z[4])
    evaluated = evaluate(tuple(best[:4]))
    assert evaluated is not None
    losses, rates = evaluated
    baseline = oracles[(oracles.scenario == "published") & (oracles.kind == "geometric")].iloc[0]
    return {
        "kind": "geometric",
        "rho": float(best[0]),
        "k_pi": float(best[1]),
        "k_x": float(best[2]),
        "decay": float(best[3]),
        "max_relative_regret": float(np.max(losses / benchmark - 1)),
        "central_cost_percent": float(
            100 * (losses[labels.index("published")] / baseline.loss - 1)
        ),
        "scenarios": [
            {
                "scenario": label,
                "loss": float(losses[j]),
                "rate_sd": float(rates[j]),
                "oracle_loss": float(benchmark[j]),
                "relative_regret": float(losses[j] / benchmark[j] - 1),
            }
            for j, label in enumerate(labels)
        ],
        "optimizer_attempts": attempts,
        "scope": "Finite scenario menu, not full confidence-set robustness. Geometric mean information age <=12 quarters; oracle is best of tuned current, rolling13, or fading within same bound.",
    }


def policy_run(root: Path) -> dict:
    """Retune gains/inertia under each mix and form one fixed robust policy."""
    from eolie.memory_design import RATE_CAP, plain_record, tune_design

    empirical = json.loads((root / "results/eolie_shock_mix_empirical.json").read_text())
    scenarios = scenario_parameters(empirical)
    previous: dict[str, list[dict]] = {kind: [] for kind in ("current", "rolling", "geometric")}
    full = []
    for scenario in scenarios:
        params = Params(**scenario["params"])
        for kind in ("current", "rolling", "geometric"):
            row = tune_design(
                kind,
                params=params,
                cap=RATE_CAP,
                window=13,
                decay_max=12 / 13,
                starts=previous[kind],
                thorough=False,
            )
            previous[kind] = [row]
            full.append({**row, "scenario": scenario["scenario"], "category": scenario["category"]})
        print("Scored mix", scenario["scenario"], flush=True)
    table = pd.DataFrame([plain_record(row) for row in full])
    table["gain_percent"] = 0.0
    for scenario, group in table.groupby("scenario"):
        current = float(group.loc[group.kind == "current", "loss"].iloc[0])
        table.loc[group.index, "gain_percent"] = 100 * (1 - group.loss / current)
    table.to_csv(root / "results/eolie_shock_mix_policy.csv", index=False)
    robust = robust_fading(scenarios, table)
    report = {
        "policy_scope": "Gains/inertia retuned for every mix. Fading decay freely chosen with mean age<=12quarters; rolling window fixed13. This fixes an interpretable bounded memory family, not global optimum over all histories.",
        "scenarios": scenarios,
        "selected": table.to_dict(orient="records"),
        "robust": robust,
    }
    audit = audit_policy_report(report)
    (root / "results/eolie_shock_mix_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    (root / "results/eolie_shock_mix_policy.json").write_text(json.dumps(report, indent=2) + "\n")
    (root / "results/eolie_shock_mix_optimizer.json").write_text(json.dumps(full, indent=2) + "\n")
    fig, ax = plt.subplots(figsize=(10, 5), constrained_layout=True)
    for kind, color, label in [
        ("rolling", "#c98738", "Rolling13"),
        ("geometric", "#087e8b", "Fading, age<=12"),
    ]:
        chosen = table[table.kind == kind]
        ax.plot(np.arange(len(chosen)), chosen.gain_percent, "o-", label=label, color=color)
    ax.set_xticks(
        np.arange(len(scenarios)),
        [s["scenario"].replace("_", " ") for s in scenarios],
        rotation=45,
        ha="right",
        fontsize=8,
    )
    ax.set_ylabel("Gain over retuned current-inflation rule (%)")
    ax.set_title("Averaging under training-supported shock mixes and spending stress tests")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    for suffix in ("pdf", "png"):
        fig.savefig(root / "figures" / f"eolie_shock_mix_policy.{suffix}", dpi=170)
    plt.close(fig)
    return report


def audit_policy_report(report: dict) -> dict:
    """Reconstruct covariances with independently rescaled parameter objects."""
    from eolie.memory_design import RATE_CAP, solve_design

    scenarios = {s["scenario"]: Params(**s["params"]) for s in report["scenarios"]}
    maximum = 0.0
    for row in report["selected"]:
        solution = solve_design(
            row["kind"],
            row["rho"],
            row["k_pi"],
            row["k_x"],
            params=scenarios[row["scenario"]],
            window=int(row["window"]),
            decay=row["decay"],
        )
        measured = moments(solution)
        maximum = max(
            maximum, abs(measured["loss"] - row["loss"]), abs(measured["rate_sd"] - row["rate_sd"])
        )
    robust = report["robust"]
    nominal = next(
        r for r in report["selected"] if r["kind"] == "geometric" and r["scenario"] == "published"
    )
    breaches = []
    for row in robust["scenarios"]:
        params = scenarios[row["scenario"]]
        solution = solve_design(
            "geometric",
            robust["rho"],
            robust["k_pi"],
            robust["k_x"],
            params=params,
            decay=robust["decay"],
        )
        measured = moments(solution)
        maximum = max(
            maximum, abs(measured["loss"] - row["loss"]), abs(measured["rate_sd"] - row["rate_sd"])
        )
        if measured["rate_sd"] > RATE_CAP + 1e-7:
            raise AssertionError("Robust policy violates a declared scenario cap")
        nominal_moments = moments(
            solve_design(
                "geometric",
                nominal["rho"],
                nominal["k_pi"],
                nominal["k_x"],
                params=params,
                decay=nominal["decay"],
            )
        )
        if nominal_moments["rate_sd"] > RATE_CAP + 1e-7:
            breaches.append({"scenario": row["scenario"], "rate_sd": nominal_moments["rate_sd"]})
    if maximum > 1e-7:
        raise AssertionError("Shock-mixture covariance reconstruction failed")
    return {
        "passed": True,
        "max_reconstruction_error": maximum,
        "nominal_rule_cap_breaches": breaches,
        "selected_policy_rows": len(report["selected"]),
        "robust_scenarios": len(robust["scenarios"]),
    }


def main() -> None:
    """Run the deliberately limited empirical shock-composition experiment."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--draws", type=int, default=40)
    parser.add_argument("--policy-only", action="store_true")
    parser.add_argument("--with-policy", action="store_true")
    arguments = parser.parse_args()
    if not arguments.policy_only:
        report = empirical_run(arguments.root, arguments.draws)
        print(
            json.dumps(
                {"fit": report["fit"], "synthetic_recovery": report["synthetic_recovery"]}, indent=2
            )
        )
    if arguments.policy_only or arguments.with_policy:
        print(json.dumps(policy_run(arguments.root)["robust"], indent=2))


if __name__ == "__main__":
    main()
