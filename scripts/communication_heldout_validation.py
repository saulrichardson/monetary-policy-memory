"""Held-out forecast accuracy of the economy against two no-model baselines.

Run: uv run python scripts/communication_heldout_validation.py [--seed 20261210]

Reads results/eolie_shock_mix_predictions.csv, the stored forecasts for
2008-2026 made with parameters fixed on 1984Q1-2007Q4 data. Scores the model
(estimated shock sizes), persistence (the last observed value) and the
training-period mean on the same targets, and attaches paired circular
block-bootstrap intervals (blocks of four quarters) to the difference in mean
squared error between the model and each baseline. Writes
results/communication/heldout_validation.csv.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BLOCK = 4
RESAMPLES = 2000


def block_interval(diff: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    """95% circular block-bootstrap interval for the mean of ``diff``."""
    n = len(diff)
    blocks = int(np.ceil(n / BLOCK))
    means = np.empty(RESAMPLES)
    for r in range(RESAMPLES):
        starts = rng.integers(0, n, size=blocks)
        index = (starts[:, None] + np.arange(BLOCK)[None, :]).ravel()[:n] % n
        means[r] = diff[index].mean()
    lo, hi = np.quantile(means, [0.025, 0.975])
    return float(lo), float(hi)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261210)
    args = parser.parse_args()
    rng = np.random.default_rng(args.seed)
    data = pd.read_csv(ROOT / "results" / "eolie_shock_mix_predictions.csv").dropna(subset=["observed"])
    rows = []
    for (variable, horizon), g in data.groupby(["variable", "horizon"]):
        g = g.sort_values("target")
        err = {k: (g[k] - g.observed).to_numpy() for k in ("estimated_mix", "persistence", "training_mean")}
        row = {"variable": variable, "horizon": int(horizon), "n": len(g),
               "model_rmse": float(np.sqrt(np.mean(err["estimated_mix"] ** 2))),
               "persistence_rmse": float(np.sqrt(np.mean(err["persistence"] ** 2))),
               "mean_rmse": float(np.sqrt(np.mean(err["training_mean"] ** 2)))}
        for name in ("persistence", "training_mean"):
            diff = err["estimated_mix"] ** 2 - err[name] ** 2
            lo, hi = block_interval(diff, rng)
            row[f"mse_minus_{name}"] = float(diff.mean())
            row[f"mse_minus_{name}_lo"] = lo
            row[f"mse_minus_{name}_hi"] = hi
        rows.append(row)
    out = ROOT / "results" / "communication" / "heldout_validation.csv"
    pd.DataFrame(rows).to_csv(out, index=False, float_format="%.4f")
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
