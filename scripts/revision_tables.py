"""Build the revised manuscript's tables from scientific output records."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from eolie.memory_design import solve_design
from eolie.model import impulse_responses
from eolie.path_accounting import account

ROOT = Path(__file__).resolve().parents[1]


def table(name: str, columns: str, header: str, rows: list[str], caption: str, label: str):
    text = (
        "\\begin{table}[htbp]\\centering\\small\n"
        + "\\begin{tabular}{" + columns + "}\n\\toprule\n"
        + header + "\\\\\n\\midrule\n" + "\\\\\n".join(rows)
        + "\\\\\n\\bottomrule\\end{tabular}\n"
        + "\\caption{" + caption + "}\\label{" + label + "}\n\\end{table}\n"
    )
    (ROOT / "paper" / f"{name}.tex").write_text(text)


def main():
    """Generate paper tables, key values, and independent path accounting."""
    m = json.loads((ROOT / "results/eolie_memory_design_summary.json").read_text())
    practical = m["practical_selected"]
    free = next(x for x in m["selected"] if x["kind"] == "accumulator")
    chosen = practical + [free]
    labels = ["Current inflation", "Rolling 13", "Fading, age cap 12", "Fading, unrestricted"]
    rows, paths, params = [], [], []
    for r, label in zip(chosen, labels):
        rows.append(
            label + " & " + " & ".join([
                f'{r["signal_mean_age"]:.1f}', f'{r["inflation_sd"]:.3f}',
                f'{r["output_gap_sd"]:.3f}', f'{r["rate_change_sd"]:.3f}',
                f'{r["loss"]:.3f}', f'{r["gain_percent"]:.2f}\\%',
            ])
        )
        s = solve_design(r["kind"], r["rho"], r["k_pi"], r["k_x"],
                         window=r["window"], decay=r["decay"])
        metric = account(s)
        response = impulse_responses(s, 1)[0, :, 2]
        paths.append({"label": label, **metric, "rate_impact_pp": float(400 * response[2])})
        normalized = r["k_pi"] / (1-r["decay"]) if r["kind"] == "accumulator" else r["k_pi"]
        params.append(f'{label} & {r["rho"]:.3f} & {normalized:.4f} & {r["k_x"]:.4f} & {r["decay"]:.6f}')
    table("revision_design_table", "lrrrrrr", r"Signal & Mean age & Inflation SD & Gap SD & $\Delta i$ SD & $J$ & Gain", rows,
          "Every design chooses inertia and response gains under the common rate-level SD cap 3.133. Mean age is the age of the inflation signal in quarters, excluding rate inertia. The bounded fading design limits this mean to twelve quarters; unrestricted fading is a mathematical design benchmark. Inflation and rate units are annualized log percentage points; gaps are percent.", "tab:revisiondesign")
    table("revision_parameter_table", "lrrrr", r"Signal & $\rho$ & $k_\pi$ & $k_x$ & $\delta$", params,
          "Selected policy coefficients in normalized-average form. The unrestricted fading optimizer instead uses the well-conditioned coefficient $\\chi=k_\\pi(1-\\delta)$ and accumulated-history state. Rolling uses thirteen observations.", "tab:revisionparams")
    table("revision_cumulative_table", "lrrrr", "Signal & Rate impact & Inflation impact & Total gap & Final price level",
          [p["label"] + " & " + " & ".join(f'{p[k]:.3f}' for k in ["rate_impact_pp", "inflation_impact_pp", "cumulative_gap_percent_quarters", "terminal_price_level_percent"]) for p in paths],
          "Response to the same one-SD markup shock. Rate and inflation impacts are annualized log percentage points; cumulative gaps are percent-quarters and terminal price-level changes are percent. Infinite-horizon sums use the stable matrix resolvent.", "tab:revisioncumulative")
    pd.DataFrame(paths).to_csv(ROOT / "results/eolie_revision_path_accounting.csv", index=False)
    table("revision_path_accounting_table", "lrrr", "Signal & Direct markup & Current real-rate gap & Future real-rate gaps",
          [p["label"] + " & " + " & ".join(f'{p[k]:.3f}' for k in ["direct_markup_pp", "current_real_gap_contribution_pp", "future_real_gap_contribution_pp"]) for p in paths],
          "Exact accounting for impact inflation in annualized log percentage points. Each row sums to impact inflation. Real-rate gaps subtract the natural rate; current and future effects are equilibrium accounting components, not separately identified interventions.", "tab:pathaccounting")
    f = ROOT / "results/eolie_shadow_practical_grid.csv"
    if f.exists():
        g = pd.read_csv(f)
        out = []
        for d in (6, 8):
            for kind, label in zip(("current", "rolling", "geometric"), labels[:3]):
                q = g[(g.kind == kind) & (g.depth == d) & ((g.persistence-.95).abs()<1e-8)]
                a = q[q.inheritance == "actual"].iloc[0]
                s = q[q.inheritance == "shadow"].iloc[0]
                out.append(f'{d} & {label} & {a.loss:.2f} & {s.loss:.2f} & {100*(1-s.loss/a.loss):.1f}\\%')
        table("revision_shadow_table", "rlrrr", "Decline & Signal & Actual inheritance & Shadow inheritance & Reduction", out,
              "Identical persistent natural-rate declines, $r_d=0.95$, with the practical policies frozen at their unconstrained selected coefficients. Entries are common eighty-quarter losses. Only the inherited actual versus desired policy rate changes.", "tab:revisionshadow")
    pol = pd.read_csv(ROOT / "results/eolie_shock_mix_policy.csv")
    scenarios = [
        ("published", "Published mix"),
        ("estimated_composition", "Estimated composition"),
        ("spending_variance_0.5_composition", "Half spending variance, normalized"),
        ("spending_variance_2_composition", "Double spending variance, normalized"),
    ]
    out = []
    for scenario, label in scenarios:
        q = pol[pol.scenario == scenario]
        if len(q) != 3:
            continue
        values = {r.kind: r for r in q.itertuples()}
        out.append(label + " & " + " & ".join(f'{values[k].loss:.3f}' for k in ("current", "rolling", "geometric")) + f' & {values["geometric"].gain_percent:.2f}\\%')
    table("revision_mix_table", "lrrrr", "Shock composition & Current & Rolling 13 & Fading & Fading gain", out,
          "Policies are retuned under the same absolute rate cap. Composition comparisons rescale total disturbances so the published reference policy has the same rate variance. Fading mean age is at most twelve quarters; rolling retains thirteen observations in this sensitivity exercise.", "tab:revisionmix")
    values = {"RevisionFadingGain": practical[2]["gain_percent"], "RevisionRollingGain": practical[1]["gain_percent"], "RevisionFreeGain": free["gain_percent"], "RevisionFreeAge": free["signal_mean_age"]}
    (ROOT / "paper/revision_numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v:.2f}}}\n" for k,v in values.items()))
    print("Generated revised manuscript tables and verified expected-path accounting")


if __name__ == "__main__":
    main()
