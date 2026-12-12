"""Build manuscript tables for credibility, preferences, and forecast diagnosis."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def table(path: str, columns: str, header: str, rows: list[str], caption: str) -> None:
    content = [r"\begin{table}[htbp]\centering\small",
               rf"\begin{{tabular}}{{{columns}}}\toprule", header + r"\\\midrule",
               *rows, r"\bottomrule\end{tabular}", rf"\caption{{{caption}}}", r"\end{table}"]
    (ROOT / "paper" / path).write_text("\n".join(content)+"\n")


def main() -> None:
    c = pd.read_csv(ROOT / "results/eolie_credibility_grid.csv")
    rows = []
    for hazard in [0., .01, .05, .1, .2, .3]:
        group = c[np.isclose(c.hazard, hazard)]
        if group.empty:
            continue
        values = []
        for inheritance in ["actual", "shadow"]:
            for kind in ["current", "rolling", "geometric"]:
                match = group[(group.inheritance == inheritance) & (group.kind == kind)]
                assert len(match) == 1 and match.iloc[0].status == "converged"
                values.append(f"{match.iloc[0].expected_loss:.2f}")
        rows.append(f"{100*hazard:g}\\% & " + " & ".join(values) + r"\\")
    table("credibility_loss_table.tex", "lrrrrrr",
          r"Hazard & \multicolumn{3}{c}{Actual inheritance} & \multicolumn{3}{c}{Shadow inheritance}"
          r"\\ & Current & Rolling & Fading & Current & Rolling & Fading",
          rows, "Expected realized eighty-quarter loss under permanent abandonment risk. "
          "Coefficients stay fixed; every switch leads to the same current-inflation/actual-rate fallback. "
          "The disturbance is the common severe downturn. Expectations account for each possible switch.")
    rows = []
    for hazard in [0., .05, .1, .2, .3]:
        q = c[np.isclose(c.hazard, hazard) & (c.kind == "geometric") & (c.inheritance == "shadow")]
        if q.empty:
            continue
        r = q.iloc[0]
        rows.append(f"{100*hazard:g}\\% & {r.initial_gap:.2f} & "
                    f"{r.expected_gap_trough:.2f} & {r.expected_floor_quarters:.1f} & "
                    f"{r.expected_contraction_quarters_below_minus_0_1:.1f} & "
                    f"{r.survival_loss:.2f} & {r.expected_loss:.2f}" + r"\\")
    table("credibility_outcomes_table.tex", "lrrrrrr",
          r"Hazard & Initial gap & Exp. trough & Exp. zero & Exp. contraction & Surv. loss & Exp. loss",
          rows, "Bounded fading with shadow inheritance. Gaps are percent; durations are quarters, "
          "with contraction defined as an output gap below $-0.1\\%$. Expected trough averages the "
          "trough of each realized path. Survival loss conditions on no abandonment throughout the "
          "scored episode, while agents still anticipate its possibility. Expected loss averages "
          "realized squared deviations, not the square of average outcomes.")
    o = pd.read_csv(ROOT / "results/eolie_objective_retuned.csv")
    rows = []
    for weight in [.25, .5, 1., 2., 4.]:
        group = o[np.isclose(o.output_weight, weight) & np.isclose(o.rate_weight, .02)]
        values = {kind: group[group.kind == kind].iloc[0] for kind in ["current", "rolling", "geometric"]}
        a, b, g = (values[k] for k in ["current", "rolling", "geometric"])
        rows.append(f"{weight:g} & {a.loss:.3f} & {b.loss:.3f} & {g.loss:.3f} & "
                    f"{int(b.window)} & {100*(1-g.loss/a.loss):.2f}\\%" + r"\\")
    table("objective_weights_table.tex", "lrrrrr",
          r"Gap weight & Current $J$ & Rolling $J$ & Fading $J$ & Window & Fading gain",
          rows, "Every policy family is retuned under each output-variance weight, with rate weight "
          "$0.02$ and the same rate-SD cap. Rolling windows span one to twenty-five observations; "
          "fading mean age is at most twelve quarters. Scores across rows embody different preferences.")
    f = pd.read_csv(ROOT / "results/eolie_forecast_diagnosis_metrics.csv")
    labels = {"source": "Published policy, fixed means", "policy": "Training-selected policy only",
              "means": "Training-selected means only", "state": "Training-selected state history only",
              "persistence": "Persistence", "training_mean": "Training mean"}
    rows = []
    for method, label in labels.items():
        q = f[(f.period == "All 2008–26") & (f.horizon == 4) & (f.method == method)]
        values = {variable: float(q[q.variable == variable].rmse.iloc[0])
                  for variable in ["rate", "inflation"]}
        rows.append(f"{label} & {values['rate']:.3f} & {values['inflation']:.3f}" + r"\\")
    table("forecast_diagnosis_table.tex", "lrr", "Specification & Rate RMSE & Inflation RMSE",
          rows, "Four-quarter projections on common post-training targets. Each change is selected "
          "using only pre-2008 rate forecast errors, then frozen. The later assessment is retrospective "
          "because those historical outcomes were previously examined. Units are annualized log percentage points.")


if __name__ == "__main__":
    main()
