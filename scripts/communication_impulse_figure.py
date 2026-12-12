"""Figure: responses to a markup shock under the current and fading rules.

Run: uv run python scripts/communication_impulse_figure.py
Reads results/communication/impulse_example.csv (from
scripts/communication_impulse_example.py); writes
figures/communication/impulse_responses.png.
"""

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, GRID = "#1f1f1f", "#5c5c5c", "#e6e6e6"
RULES = [("current", "#2370cd", "current rule"), ("fading", "#c45e1b", "fading rule")]
SETTINGS = [
    ((1.0, 1.0), "Everyone understands and believes\n(λ, λᵢ) = (1, 1)"),
    ((1.0, 0.2), "Understood, rate path not believed\n(λ, λᵢ) = (1, .2)"),
    ((0.2, 0.2), "Household-like beliefs\n(λ, λᵢ) = (.2, .2)"),
]
ROWS = [
    ("inflation", "Inflation\n(points from target)"),
    ("output_gap", "Output gap\n(% from capacity)"),
    ("rate", "Policy rate\n(points from normal)"),
]


def main() -> None:
    data = pd.read_csv(ROOT / "results" / "communication" / "impulse_example.csv")
    data = data[data.quarter <= 20]
    fig, axes = plt.subplots(3, 3, figsize=(10, 6.6), sharex=True, sharey="row", constrained_layout=True)
    for j, ((lam, lam_i), title) in enumerate(SETTINGS):
        block = data[(data.lam == lam) & (data.lam_i == lam_i)]
        for i, (column, ylabel) in enumerate(ROWS):
            ax = axes[i, j]
            ax.axhline(0, color=MUTED, linewidth=0.8)
            for rule, color, label in RULES:
                series = block[block.rule == rule]
                ax.plot(series.quarter, series[column], color=color, linewidth=2, label=label)
            ax.grid(axis="y", color=GRID, linewidth=0.8)
            ax.tick_params(colors=MUTED, labelsize=8, length=0)
            for side in ("top", "right", "left"):
                ax.spines[side].set_visible(False)
            ax.spines["bottom"].set_color(MUTED)
            if i == 0:
                ax.set_title(title, fontsize=9, color=INK)
            if j == 0:
                ax.set_ylabel(ylabel, fontsize=8.5, color=INK)
            if i == 2:
                ax.set_xlabel("Quarters after the shock", fontsize=8.5, color=INK)
                ax.set_xticks([0, 4, 8, 12, 16, 20])
    axes[0, 0].annotate("inflation starts lower", xy=(0, 1.65), xytext=(4.5, 1.45), fontsize=7.5, color=INK,
                        arrowprops={"arrowstyle": "-", "color": MUTED, "linewidth": 0.6})
    axes[0, 0].annotate("make-up: below target", xy=(5, -0.27), xytext=(7.5, 0.55), fontsize=7.5, color=INK,
                        arrowprops={"arrowstyle": "-", "color": MUTED, "linewidth": 0.6})
    axes[2, 0].annotate("the rate barely moves", xy=(6, 0.12), xytext=(8, 0.5), fontsize=7.5, color=INK,
                        arrowprops={"arrowstyle": "-", "color": MUTED, "linewidth": 0.6})
    axes[0, 2].legend(frameon=False, fontsize=8, loc="upper right")
    fig.suptitle("After a rise in firms' markups: the same shock under the two rules", fontsize=11, color=INK,
                 x=0.01, ha="left")
    out = ROOT / "figures" / "communication" / "impulse_responses.png"
    fig.savefig(out, dpi=200, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
