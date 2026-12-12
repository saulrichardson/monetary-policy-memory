"""Show what inflation filtering adds to an already cumulative rate rule."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .memory_design import solve_record
from .model import coefficients, impulse_responses
from .path_accounting import account


def inflation_history_weights(kind: str, gain: float, horizon: int, *,
                              window: int = 1, decay: float = 0.0) -> np.ndarray:
    """Return the lag weights on inflation in the LEVEL of an increment rule.

    All rules already integrate their inflation signal once. These are policy
    identities for a given inflation history, not equilibrium impulse responses.
    The cumulative output-feedback component is separate and identical in form.
    """
    lag = np.arange(horizon)
    if kind == "current":
        return np.full(horizon, gain)
    if kind == "rolling" and window >= 1:
        return gain * np.minimum(lag + 1, window) / window
    if kind == "geometric" and 0 <= decay < 1:
        return gain * (1 - decay ** (lag + 1))
    raise ValueError("Use a supported normalized inflation filter.")


def run(root: Path) -> dict:
    """Reconstruct frozen practical designs and render a common-shock comparison."""
    selected = json.loads((root / "results/eolie_memory_design_selected.json").read_text())
    rows = selected["practical_selected"]
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(10.6, 6.4))
    fig.subplots_adjust(top=.82, bottom=.10, left=.09, right=.98, hspace=.46, wspace=.27)
    palette = {"current": "#293e51", "rolling": "#be702a", "geometric": "#087e8b"}
    names = {"current": "Current inflation", "rolling": "Rolling (13 quarters)",
             "geometric": "Fading (mean age 12 quarters)"}
    metrics, paths = [], []
    horizon = 1000
    plotted = 41
    for row in rows:
        kind = row["kind"]
        s = solve_record(row)
        r = impulse_responses(s, horizon + 1)[:, :, 2]
        # The markup impulse has no natural-rate component.
        real = 400 * (r[:-1, 2] - r[1:, 0])
        c = coefficients(s.params)
        discount_weight = (1 - s.params.beta ** (np.arange(horizon) + 1)) / (1-s.params.beta)
        restraint = c["kappa"] / c["a"] * np.cumsum(discount_weight * real)
        exact = account(s)
        long_sum = 100 * float(r[:-1, 1].sum())
        exact_sum = exact["cumulative_gap_percent_quarters"]
        if abs(long_sum-exact_sum) > 1e-9:
            raise RuntimeError("Impulse horizon does not recover the exact cumulative gap.")
        significant = np.flatnonzero(abs(100*r[:-1, 1]) > .01)
        metrics.append({
            "kind": kind, "rho": row["rho"], "loss": row["loss"],
            "rate_impact_pp": float(400*r[0, 2]),
            "rate_peak_pp": float(400*r[np.argmax(r[:, 2]), 2]),
            "rate_peak_quarter": int(np.argmax(r[:, 2])),
            "output_trough_percent": float(100*r[:, 1].min()),
            "quarters_below_minus_005_percent": int(np.sum(100*r[:-1, 1] < -.05)),
            "output_settled_within_001_percent_from_quarter": (
                int(significant[-1]+1) if len(significant) else 0),
            "negative_output_area_pp_quarters": float(-100*np.minimum(r[:-1, 1], 0).sum()),
            "positive_output_area_pp_quarters": float(100*np.maximum(r[:-1, 1], 0).sum()),
            "cumulative_gap_sum_error": abs(long_sum-exact_sum),
            "restraint_sum_error_pp": abs(restraint[-1] +
                exact["current_real_gap_contribution_pp"] +
                exact["future_real_gap_contribution_pp"]),
            **exact,
        })
        for ax, y in zip(axes.flat, [400*r[:-1, 0], 100*r[:-1, 1],
                                    400*r[:-1, 2], restraint]):
            ax.plot(np.arange(plotted), y[:plotted], lw=2, color=palette[kind],
                    label=names[kind])
        for t in range(horizon):
            paths.append({"kind": kind, "quarter": t, "inflation_pp": 400*r[t, 0],
                          "output_gap_percent": 100*r[t, 1], "rate_deviation_pp": 400*r[t, 2],
                          "expected_real_rate_gap_pp": real[t],
                          "accumulated_inflation_restraint_pp": restraint[t]})
    panels = [
        ("A. Inflation rises less despite a smaller first rate move", "Inflation (annualized log pp)"),
        ("B. A gentler contraction can last longer", "Output gap (percent)"),
        ("C. Inflation memory delays the peak rate response", "Rate deviation (annualized log pp)"),
        ("D. Expected later restraint affects inflation today", "Reduction in impact inflation (pp)"),
    ]
    for ax, (title, units) in zip(axes.flat, panels):
        ax.axhline(0, color="#9da6ae", lw=.7, zorder=0)
        ax.set(title=title, ylabel=units, xlabel="Quarters after the same markup innovation")
        ax.set_xlim(0, plotted-1)
        ax.tick_params(labelsize=9)
        ax.title.set_fontsize(10)
    fig.suptitle("Extra inflation memory changes the timing of restraint", fontsize=15, y=.99)
    fig.text(.5, .945, "All three rules have full rate persistence; each is tuned under the same objective and rate cap.",
             ha="center", fontsize=10)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center",
               bbox_to_anchor=(.5, .918), ncol=3, frameon=False, fontsize=9)
    for ext in ("pdf", "png"):
        fig.savefig(root / f"figures/eolie_contribution_timing.{ext}", dpi=180)
    plt.close(fig)
    pd.DataFrame(paths).to_csv(root / "results/eolie_contribution_paths.csv", index=False)
    result = {
        "claim": "An additional inflation-history filter improves the stated stabilization objective beyond an already history-dependent interest-rate rule.",
        "shock": "One published-SD markup innovation; no later surprises; zero starting history.",
        "metrics": metrics,
        "duration_definition": "Report both quarters below -0.05 percent and last absolute gap exceeding 0.01 percent plus one; quarter zero is impact.",
        "panel_d_definition": "Cumulative over dates 0..h of (kappa/a)*(1+beta+...+beta^h)*400*q_h. Positive numbers reduce impact inflation; all paths are solved jointly.",
    }
    (root / "results/eolie_contribution_summary.json").write_text(json.dumps(result, indent=2)+"\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    result = run(args.root)
    print(json.dumps(result, indent=2))
