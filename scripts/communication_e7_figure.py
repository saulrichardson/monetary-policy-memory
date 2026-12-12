"""E7 depth sweep: episode loss by size of the natural-rate decline, by belief point.

Run: uv run python scripts/communication_e7_figure.py
Reads results/communication/e7_depth_sweep_gain0.08.csv; writes
figures/communication/e7_depth_sweep.png.
"""

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results" / "communication"
INK, MUTED, GRID = "#1f1f1f", "#5c5c5c", "#e6e6e6"

# Categorical slots 1-4 (dataviz reference palette, validated adjacent-pairs, light).
SERIES = [
    ((0.2, 0.2), "Households (.2, .2)", "#257de0"),
    ((0.5, 0.2), "Told directly (.5, .2)", "#f47230"),
    ((0.8, 0.8), "Professionals (.8, .8)", "#00b894"),
    ((1.0, 1.0), "Fully model-consistent (1, 1)", "#f2a600"),
]


def main() -> None:
    d = pd.read_csv(R / "e7_depth_sweep_gain0.08.csv")
    gone_rows = []  # (label, colour, depths) for each setting/rule with no consistent path
    for (lam, lam_i), label, col in SERIES:
        here = d[(d.lam == lam) & (d.lam_i == lam_i)]
        for rule in ("fading", "current"):
            r = here[(here.rule == rule) & (here.status != "converged")
                     & (here.existence == "none")]
            if len(r):
                gone_rows.append((f"{label.split(' (')[0]}, {rule}", col, r.depth.to_numpy()))
    fig, (top, ax) = plt.subplots(2, 1, figsize=(8.2, 6.0), sharex=True,
                                  gridspec_kw={"height_ratios": [1.3, 6]},
                                  constrained_layout=True)
    for (lam, lam_i), label, col in SERIES:
        here = d[(d.lam == lam) & (d.lam_i == lam_i)]
        for rule, ls, lw in (("fading", "-", 2.0), ("current", "--", 1.4)):
            ok = here[(here.rule == rule) & (here.status == "converged")].sort_values("depth")
            ax.plot(ok.depth, ok.loss, ls, color=col, lw=lw, marker="o", ms=4,
                    mec="white", mew=1)
        last = here[(here.rule == "fading") & (here.status == "converged")].sort_values("depth")
        ax.annotate(label, (last.depth.iloc[-1], last.loss.iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", fontsize=8.5, color=INK, va="center")
    for k, (name, col, depths) in enumerate(gone_rows):
        top.plot(depths, [k] * len(depths), marker="x", ms=7, mew=2, color=col, ls="none")
    top.set_yticks(range(len(gone_rows)), [g[0] for g in gone_rows])
    top.set_ylim(-0.6, len(gone_rows) - 0.4)
    top.invert_yaxis()
    top.set_title("× = no consistent path exists at this fall (proved by exact search)",
                  fontsize=8.5, color=MUTED, loc="left")
    for sp in ("top", "right", "left"):
        top.spines[sp].set_visible(False)
    top.spines["bottom"].set_color(GRID)
    top.tick_params(colors=MUTED, labelsize=8, left=False)
    top.grid(axis="x", color=GRID, lw=0.6)
    ax.set_yscale("log")
    ax.set_xlim(0.8, 7.6)
    ax.set_xticks([1, 2, 3, 4, 5, 6])
    ax.grid(axis="y", color=GRID, lw=0.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8.5)
    ax.set_xlabel("Fall in the natural rate (percentage points)", color=INK, fontsize=9.5)
    ax.set_ylabel("Episode loss, squared percentage points summed\nover 80 quarters (log scale)", color=INK, fontsize=9.5)
    fig.suptitle("Recession loss by depth: slow learning, missed cuts remembered",
                 color=INK, fontsize=10.5, x=0.02, ha="left")
    ax.plot([], [], "-", color=MUTED, lw=2, label="fading rule (retuned)")
    ax.plot([], [], "--", color=MUTED, lw=1.4, label="current rule (retuned)")
    ax.legend(frameon=False, fontsize=8.5, loc="lower right", labelcolor=INK)
    out = ROOT / "figures" / "communication" / "e7_depth_sweep.png"
    fig.savefig(out, dpi=180, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
