"""E6 belief surface with the Stage D evidence regions.

Run: uv run python scripts/communication_e6_figure.py
Reads results/communication/e6_surface_summary_gain{0.08,0.25}.csv; writes
figures/communication/e6_belief_surface.png.
"""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results" / "communication"

# Sequential blue ramp, steps 100-700 (dataviz reference palette, light mode).
BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
EDGES = [0, 1, 2.5, 5, 10, 15, 25, 40]
INK, MUTED, SURFACE, MISSING = "#1f1f1f", "#5c5c5c", "#ffffff", "#e6e6e6"

# Declared regions (src/communication_beliefs/bounds.py REGIONS); x = lam_i, y = lam.
BOXES = [
    ("H", (0.0, 0.3), (0.0, 0.3), "-"),
    ("T", (0.0, 0.3), (0.3, 0.6), "--"),
    ("P", (0.8, 1.0), (0.8, 1.0), "-"),
]

# The three mechanisms named in the text, placed on the slow-learning panel: (x, y, label).
MECHANISMS = [
    (0.15, 0.85, "Direct response\nto cumulative misses"),
    (0.62, 0.30, "Current rule's smoothing\nalready does the work"),
    (0.80, 0.68, "Gradual path,\nunderstood and believed"),
]


def panel(ax: plt.Axes, gain: float, cmap: ListedColormap, norm: BoundaryNorm, mechanisms: bool = False):
    s = pd.read_csv(R / f"e6_surface_summary_gain{gain:.2f}.csv")
    grid = np.round(np.linspace(0, 1, 11), 2)
    z = (s.assign(red=-s.fading_vs_current_pct)
         .pivot(index="lam", columns="lam_i", values="red")
         .reindex(index=grid, columns=grid))
    ax.set_facecolor(MISSING)
    im = ax.pcolormesh(grid, grid, np.ma.masked_invalid(z.to_numpy()), cmap=cmap, norm=norm,
                       shading="nearest", edgecolors=SURFACE, linewidth=1.5)
    for i, lam in enumerate(grid):
        for j, li in enumerate(grid):
            if np.isnan(z.iloc[i, j]):
                ax.add_patch(Rectangle((li - 0.05, lam - 0.05), 0.1, 0.1, fill=False,
                                       hatch="///", edgecolor="#bdbdbd", linewidth=0))
    for name, (x0, x1), (y0, y1), ls in BOXES:
        ax.add_patch(Rectangle((x0 - 0.05, y0 - 0.05), x1 - x0 + 0.1, y1 - y0 + 0.1,
                               fill=False, edgecolor=INK, linewidth=2, linestyle=ls))
        ax.text(x0 - 0.035, y1 + 0.035, name, fontsize=8.5, color=INK, va="top",
                ha="left", fontweight="bold",
                bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.2})
    ax.plot(1.0, 1.0, marker="*", ms=12, color=SURFACE, mec=INK, mew=1.2)
    if mechanisms:
        for x, y, label in MECHANISMS:
            ax.text(x, y, label, fontsize=7.5, color=INK, ha="center", va="center", linespacing=1.15,
                    bbox={"facecolor": SURFACE, "edgecolor": MUTED, "linewidth": 0.6,
                          "boxstyle": "round,pad=0.3", "alpha": 0.92})
    ax.set_xticks(grid[::2])
    ax.set_yticks(grid[::2])
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.05, 1.05)
    ax.set_aspect("equal")
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlabel("λᵢ: weight on the announced rate path (belief in the path)", color=INK, fontsize=9)
    ax.set_ylabel("λ: weight on model-consistent forecast (understanding)", color=INK, fontsize=9)
    ax.set_title(f"Learning speed g = {gain}", color=INK, fontsize=10, loc="left")
    return im


def main() -> None:
    cmap = ListedColormap(BLUES)
    norm = BoundaryNorm(EDGES, cmap.N)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.4), constrained_layout=True)
    for ax, g in zip(axes, (0.08, 0.25), strict=True):
        im = panel(ax, g, cmap, norm, mechanisms=g == 0.08)
    cb = fig.colorbar(im, ax=axes, shrink=0.8, ticks=EDGES, format="%g")
    cb.set_label("Loss reduction from fading memory vs current rule (%)", color=INK, fontsize=9)
    cb.ax.tick_params(colors=MUTED, labelsize=8)
    cb.outline.set_visible(False)
    fig.suptitle("Where memory pays: literature-motivated scenarios (both rules retuned at each point)",
                 color=INK, fontsize=11, x=0.02, ha="left")
    fig.text(0.02, -0.03,
             "Boxes, fixed before the map was computed: H households (surveys, lab without projections); "
             "T told directly (lab with outcome projections, dashed); P professional forecasters and markets.\n"
             "Star: fully model-consistent expectations (1, 1). A setting (λ, λᵢ) sits at row λ, column λᵢ. "
             "Hatched: at least one of the two rules cannot meet the rate-volatility cap. Colour bins are uneven (see scale).",
             fontsize=8, color=MUTED)
    out = ROOT / "figures" / "communication" / "e6_belief_surface.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor=SURFACE)
    print(out)


if __name__ == "__main__":
    main()
