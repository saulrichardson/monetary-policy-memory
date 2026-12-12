"""Generate historical floor-evaluation tables from the paired score artifact."""

from __future__ import annotations

import pandas as pd
from paper_tables import PAPER, ROOT, table


def main() -> None:
    """Keep manuscript comparisons tied to all prespecified primary outcomes."""
    scores = pd.read_csv(ROOT / "results/eolie_floor_validation_metrics.csv")
    primary = scores[(scores.mean_mode == "frozen") & (scores.observed_floor == 0)]
    methods = ["floor", "linear", "clipped", "persistence", "mean_forecast"]
    rows = []
    for period, label in [("2008Q4-2015Q4", "2008--15"), ("2020Q2-2022Q1", "2020--22")]:
        for variable, outcome in [("inflation", "Inflation"), ("rate", "Rate")]:
            for horizon in (1, 4):
                r = primary[
                    (primary.period == period)
                    & (primary.variable == variable)
                    & (primary.horizon == horizon)
                ].iloc[0]
                rows.append(
                    [label, outcome, str(horizon), str(int(r.n_paired))]
                    + [f"{r[m + '_rmse']:.3f}" for m in methods]
                )
    (PAPER / "floor_validation_table.tex").write_text(
        table(
            ["Episode", "Outcome", r"$h$", r"$n$", "Floor", "Linear", "Clipped", "Last", "Mean"],
            rows,
            "Historical projection RMSE with frozen pre-2008 observation means and an observed zero-rate floor. "
            "All methods use the same targets and information dates. Last is persistence; mean is the training mean. "
            "Clipped changes only negative linear rate projections. Units are annualized log percentage points.",
            "tab:floorvalidation",
        )
    )
    pooled = primary[primary.period == "pooled_low_rate"]
    rows = []
    for variable, label in [("inflation", "Inflation"), ("rate", "Rate")]:
        for horizon in (1, 4):
            r = pooled[(pooled.variable == variable) & (pooled.horizon == horizon)].iloc[0]
            rows.append(
                [
                    label,
                    str(horizon),
                    f"{r.mse_difference_vs_persistence:.3f}",
                    f"[{r.mse_difference_vs_persistence_block4_lo:.3f}, {r.mse_difference_vs_persistence_block4_hi:.3f}]",
                    f"{r.mse_difference_vs_linear:.3f}",
                ]
            )
    (PAPER / "floor_validation_uncertainty_table.tex").write_text(
        table(
            [
                "Outcome",
                r"$h$",
                "Floor minus last MSE",
                "95\\% block interval",
                "Floor minus linear",
            ],
            rows,
            "Pooled low-rate comparison, weighting observed targets equally. Negative differences favor the floor model. "
            "The 2,000 paired four-quarter block resamples preserve calendar spacing and resample the two episodes separately.",
            "tab:floorvalidationuncertainty",
        )
    )


if __name__ == "__main__":
    main()
