"""Do reported inflation expectations look like the model's rule-of-thumb forecaster?

Run: uv run python scripts/communication_survey_validation.py [--seed 20261210]

Two surveys of one-year-ahead inflation expectations are compared with the
extrapolative forecaster of the model (equation 3 of the report), using the
report's own parameters (g = .08 or .25, rho_b = .95) and no fitting:

* households: University of Michigan median, next 12 months (FRED series MICH);
* professionals: Survey of Professional Forecasters median CPI forecast,
  averaged over the next four quarters.

Means are frozen on 1984Q1-2007Q4 and everything is scored on 2008Q1 onward.
Each survey's deviation from its training mean is predicted by

* ``anchored``: zero, i.e. expectations stay at their usual level (no model);
* ``latest``: last quarter's four-quarter inflation, relative to its mean (no model);
* ``learner``: the model's rule of thumb, the average of rho_b^j * omega for
  j = 1..4, where omega is the running average of past inflation deviations.

The weight a survey puts on the learner is then estimated on the training
period by least squares through the origin, with a block-bootstrap interval,
and read as 1 - lambda. Writes results/communication/survey_validation.csv and
survey_weights.csv.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SURVEYS = ROOT / "data" / "communication" / "surveys"
OUT = ROOT / "results" / "communication"
RHO_B = 0.95
TRAIN = ("1984Q1", "2007Q4")
BLOCK, RESAMPLES = 4, 2000


def quarterly_inflation() -> pd.Series:
    """Annualized quarterly CPI inflation in percent, indexed by quarter."""
    cpi = pd.read_csv(ROOT / "data" / "eolie_validation" / "CPIAUCSL.csv", parse_dates=["observation_date"])
    level = cpi.set_index("observation_date").CPIAUCSL.resample("QE").mean()
    level = level[cpi.observation_date.dt.to_period("Q").value_counts().reindex(level.index.to_period("Q")).to_numpy() == 3]
    out = 400 * np.log(level).diff().dropna()
    out.index = out.index.to_period("Q")
    return out


def surveys() -> pd.DataFrame:
    """Household and professional one-year expectations by quarter."""
    mich = pd.read_csv(SURVEYS / "MICH.csv", parse_dates=["observation_date"])
    households = mich.set_index("observation_date").MICH.resample("QE").mean()
    households.index = households.index.to_period("Q")
    spf = pd.read_csv(SURVEYS / "spf_median_cpi_level.csv", na_values=["#N/A"])
    spf.index = pd.PeriodIndex.from_fields(year=spf.YEAR.astype(int), quarter=spf.QUARTER.astype(int), freq="Q")
    professionals = spf[["CPI3", "CPI4", "CPI5", "CPI6"]].mean(axis=1, skipna=False)
    return pd.DataFrame({"households": households, "professionals": professionals}).dropna()


def learner(inflation_dev: pd.Series, gain: float) -> pd.Series:
    """Rule-of-thumb forecast of average inflation over the next four quarters.

    Uses omega[t-1], which contains inflation through quarter t-1, as in the model.
    """
    omega = np.zeros(len(inflation_dev) + 1)
    for t, z in enumerate(inflation_dev.to_numpy()):
        omega[t + 1] = RHO_B * (1 - gain) * omega[t] + RHO_B * gain * z
    horizon = np.mean([RHO_B**j for j in range(1, 5)])
    return pd.Series(horizon * omega[:-1], index=inflation_dev.index)


def block_interval(x: np.ndarray, y: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    """95% circular block-bootstrap interval for the through-origin slope of y on x."""
    n = len(x)
    blocks = int(np.ceil(n / BLOCK))
    slopes = np.empty(RESAMPLES)
    for r in range(RESAMPLES):
        starts = rng.integers(0, n, size=blocks)
        index = (starts[:, None] + np.arange(BLOCK)[None, :]).ravel()[:n] % n
        slopes[r] = (x[index] @ y[index]) / (x[index] @ x[index])
    lo, hi = np.quantile(slopes, [0.025, 0.975])
    return float(lo), float(hi)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261210)
    args = parser.parse_args()
    rng = np.random.default_rng(args.seed)
    inflation = quarterly_inflation()
    survey = surveys()
    train = slice(pd.Period(TRAIN[0]), pd.Period(TRAIN[1]))
    mean_pi = inflation[train].mean()
    dev = inflation - mean_pi
    predictors = pd.DataFrame({
        "latest": dev.rolling(4).mean().shift(1),
        "learner_slow": learner(dev, 0.08),
        "learner_fast": learner(dev, 0.25),
    })
    predictors["anchored"] = 0.0
    scores, weights = [], []
    for group in ("households", "professionals"):
        target = (survey[group] - survey[group][train].mean()).rename("target")
        data = pd.concat([target, predictors], axis=1).dropna()
        fit, test = data[train], data[pd.Period("2008Q1"):pd.Period("2026Q3")]
        row = {"group": group, "n_test": len(test)}
        for name in ("anchored", "latest", "learner_slow", "learner_fast"):
            row[f"rmse_{name}"] = float(np.sqrt(np.mean((test.target - test[name]) ** 2)))
        for name in ("learner_slow", "learner_fast"):
            x, y = fit[name].to_numpy(), fit.target.to_numpy()
            slope = float((x @ y) / (x @ x))
            lo, hi = block_interval(x, y, rng)
            weights.append({"group": group, "learner": name, "n_train": len(fit), "weight_on_learner": slope,
                            "lo": lo, "hi": hi})
            row[f"rmse_fitted_{name}"] = float(np.sqrt(np.mean((test.target - slope * test[name]) ** 2)))
        scores.append(row)
    pd.DataFrame(scores).to_csv(OUT / "survey_validation.csv", index=False, float_format="%.4f")
    pd.DataFrame(weights).to_csv(OUT / "survey_weights.csv", index=False, float_format="%.4f")
    print(pd.DataFrame(scores).round(3).T.to_string())
    print(pd.DataFrame(weights).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
