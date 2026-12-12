"""Communication counterfactual: memory's value along three improvement paths.

Run: uv run python scripts/communication_threshold_figure.py
Reads results/communication/e6_surface_summary_gain{0.08,0.25}.csv (both rules
retuned at every point under the baseline rate cap) and writes
figures/communication/communication_paths.png plus the plotted values in
results/communication/communication_paths.csv.

Each panel starts from the household point (lambda, lambda_i) = (.2, .2) and
improves one kind of communication: understanding (lambda), belief in the
announced rate path (lambda_i), or both together. Gaps are points where no
rule meets the rate cap.
"""

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results" / "communication"
F = ROOT / "figures" / "communication"

# One neutral ink for both series so blue/orange keep their meaning in the
# floor figure; learning speed is carried by line style and the legend.
SERIES = {0.08: ("#3d3d3d", "-", "slow learning (g = .08)"),
          0.25: ("#8a8a8a", ":", "fast learning (g = .25)")}
INK, MUTED, GRID, BAND = "#1f1f1f", "#5c5c5c", "#e6e6e6", "#f2f2f2"
START = 0.2
PATHS = [
    ("Raise understanding λ\n(belief in path λᵢ fixed at .2)", "lam", lambda s: s.lam_i == START),
    ("Raise belief in the rate path λᵢ\n(understanding λ fixed at .2)", "lam_i", lambda s: s.lam == START),
    ("Raise both together\n(λ = λᵢ)", "lam", lambda s: s.lam == s.lam_i),
]


def main() -> None:
    rows = []
    for g in SERIES:
        s = pd.read_csv(R / f"e6_surface_summary_gain{g:.2f}.csv")
        for title, x, sel in PATHS:
            p = s[sel(s)].sort_values(x)
            for _, r in p.iterrows():
                rows.append({"path": title.split("\n")[0], "gain": g, "x": r[x],
                             "lam": r.lam, "lam_i": r.lam_i,
                             "memory_loss_reduction_pct": -r.fading_vs_current_pct,
                             "current_loss": r.current_loss, "fading_loss": r.fading_loss,
                             "fading_decay": r.fading_decay})
    data = pd.DataFrame(rows)
    data.to_csv(R / "communication_paths.csv", index=False)

    plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                         "xtick.color": MUTED, "ytick.color": MUTED})
    fig, panels = plt.subplots(2, 3, figsize=(10, 6.2), sharex="col")
    axes = panels[0]
    for ax, (title, _, _) in zip(axes, PATHS, strict=True):
        name = title.split("\n")[0]
        ax.axvspan(0.0, 0.3, color=BAND, zorder=0)
        ax.text(0.15, 24.5, "household scenario", ha="center", va="top", fontsize=7.5, color=MUTED)
        if name.startswith("Raise both"):  # professionals need both channels >= .8
            ax.axvspan(0.8, 1.0, color=BAND, zorder=0)
            ax.text(0.9, 24.5, "professional scenario", ha="center", va="top", fontsize=7.5,
                    color=MUTED)
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.axvline(START, color=MUTED, lw=0.6, ls=":")
        for g, (col, ls, lab) in SERIES.items():
            d = data[(data.path == name) & (data.gain == g)]
            ax.plot(d.x, d.memory_loss_reduction_pct, color=col, ls=ls, lw=2, label=lab,
                    marker="o", ms=4, markeredgecolor="white", markeredgewidth=0.8)
        ax.set_title(title, fontsize=9, color=INK)
        ax.set_xlim(0, 1)
        ax.set_ylim(-1.5, 25)
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_xlabel("λ")
    axes[1].set_xlabel("λᵢ")
    axes[2].set_xlabel("λ = λᵢ")
    axes[0].set_ylabel("Loss reduction from memory (%)\nfading vs current, both retuned")
    axes[1].legend(frameon=False, fontsize=8, loc="upper right", bbox_to_anchor=(1.0, 0.88),
                   labelcolor=INK)
    for ax, (title, _, _) in zip(panels[1], PATHS, strict=True):
        name = title.split("\n")[0]
        for g, (_, ls, _) in SERIES.items():
            d = data[(data.path == name) & (data.gain == g)]
            for rule, color in [("current", "#2370cd"), ("fading", "#c45e1b")]:
                ax.plot(d.x, d[f"{rule}_loss"], color=color, ls=ls, lw=1.8,
                        label=f"{rule}, g={g}")
        ax.axvline(START, color=MUTED, lw=.6, ls=":")
        ax.grid(axis="y", color=GRID, lw=.6)
        ax.set_ylim(bottom=0)
        ax.set_xlim(0, 1)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    panels[1, 0].set_ylabel("Stabilization loss (squared percentage points;\nlower is better)")
    for ax, label in zip(panels[1], ["λ", "λᵢ", "λ = λᵢ"], strict=True):
        ax.set_xlabel(label)
    panels[1, 2].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    F.mkdir(parents=True, exist_ok=True)
    fig.savefig(F / "communication_paths.png", dpi=200)
    print(data.pivot_table(index=["path", "x"], columns="gain",
                           values="memory_loss_reduction_pct").round(1).to_string())


if __name__ == "__main__":
    main()
