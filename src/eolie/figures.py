"""Self-contained figures with labeled units for the Eo-Lie investigation."""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

COLORS = {"current": "#263C50", "rolling": "#B86837", "geometric": "#168A87"}
LABELS = {
    "current": "Current inflation",
    "rolling": "12-quarter rolling average",
    "geometric": "Fading average, same mean age",
}


def save(fig: Figure, root: Path, name: str) -> None:
    """Save and close a figure in the project's two publication formats.

    Parameters
    ----------
    fig : matplotlib.figure.Figure
        Completed figure to export and then close.
    root : pathlib.Path
        Output root with an existing ``figures`` directory.
    name : str
        Filename stem, without extension. Existing PNG and PDF files with
        this stem are overwritten; the PNG is rendered at 180 dpi.

    Returns
    -------
    None
        Writes the two files and releases the Matplotlib figure.
    """
    fig.savefig(root / "figures" / f"{name}.png", dpi=180, bbox_inches="tight")
    fig.savefig(root / "figures" / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def make_figures(root: Path) -> None:
    """Render the four investigation figures from saved numerical tables.

    Parameters
    ----------
    root : pathlib.Path
        Output root containing the complete CSV results from ``eolie.run``.
        Its ``figures`` directory must exist.

    Returns
    -------
    None
        Writes paired PNG/PDF figures for reconstruction and memory weights,
        markup-shock dynamics, fair response tuning, and refined robustness.

    Notes
    -----
    Figures use a noninteractive backend and label displayed units. The
    robustness panel uses the finer-menu result and marks rate-cap violations
    rather than treating infeasible nominal-policy comparisons as regret.
    """
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.titlesize": 11,
        }
    )
    src = pd.read_csv(root / "results/eolie_replication_losses.csv")
    src = src[(src.output_weight == 1) & (src.rate_weight == 0.02)]
    fig, ax = plt.subplots(1, 2, figsize=(10.8, 3.5), layout="constrained")
    xpos = np.arange(4)
    ax[0].bar(xpos - 0.16, src.published, 0.3, label="Published", color="#A8B5BF")
    ax[0].bar(xpos + 0.16, src.reproduced, 0.3, label="Reconstructed", color="#263C50")
    ax[0].set_xticks(xpos, ["Current\nρ=0.8", "Rolling\nρ=0.8", "Current\nρ=0", "Rolling\nρ=0"])
    ax[0].set_ylabel("Quadratic stabilization loss")
    ax[0].set_title("A. Published benchmark and reconstruction")
    ax[0].legend(frameon=False, fontsize=9)
    j = np.arange(35)
    rho = 0.8
    delta = 11 / 13
    current = (1 - rho) * rho**j
    roll = np.convolve(current, np.ones(12) / 12)[: len(j)]
    geo = np.convolve(current, (1 - delta) * delta**j)[: len(j)]
    for key, val in [("current", current), ("rolling", roll), ("geometric", geo)]:
        ax[1].plot(j, val, label=LABELS[key], color=COLORS[key], lw=2)
    ax[1].set_xlabel("Quarters since inflation observation")
    ax[1].set_ylabel("Normalized weight in rate response")
    ax[1].set_title("B. Policy memory with ρ=0.8")
    ax[1].legend(frameon=False, fontsize=8)
    save(fig, root, "eolie_01_replication_memory")
    ir = pd.read_csv(root / "results/eolie_impulses.csv")
    ir = ir[(ir.shock == "markup") & (ir.quarter < 28)]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.3), layout="constrained")
    for ax, var, title, unit in zip(
        axes,
        ["inflation", "output_gap", "interest_rate"],
        ["Inflation", "Economic activity gap", "Interest rate"],
        [
            "Annualized percentage points",
            "Percent of flexible-price output",
            "Annualized percentage points",
        ],
    ):
        for kind in COLORS:
            r = ir[(ir.variable == var) & (ir.kind == kind)]
            ax.plot(r.quarter, r.response, lw=2, color=COLORS[kind], label=LABELS[kind])
        ax.axhline(0, color="#999999", lw=0.6)
        ax.set_title(title)
        ax.set_xlabel("Quarters after markup innovation")
        ax.set_ylabel(unit)
    axes[0].legend(frameon=False, fontsize=7.5)
    save(fig, root, "eolie_02_mechanism")
    grid = pd.read_csv(root / "results/eolie_memory_grid.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10.7, 3.5), layout="constrained")
    for kind in COLORS:
        r = grid[(grid.kind == kind) & (grid.window == (1 if kind == "current" else 12))]
        axes[0].plot(r.rho, r.loss, marker="o", label=LABELS[kind], color=COLORS[kind])
        activity = pd.read_csv(root / "results/eolie_activity_frontier.csv")
        best = activity[activity.kind == kind].sort_values("rate_sd_cap")
        axes[1].plot(
            best.rate_sd_cap, best.loss, marker="o", label=kind.title(), color=COLORS[kind]
        )
    axes[0].set_title("A. Source response coefficients")
    axes[1].set_title("B. Fair tuning at common rate-volatility limits")
    for ax in axes:
        ax.set_xlabel("Rate smoothing ρ")
        ax.set_ylabel("Quadratic stabilization loss")
        ax.legend(frameon=False, fontsize=8)
    axes[1].set_xlabel("Rate-level SD limit (annualized percentage points)")
    save(fig, root, "eolie_03_fair_comparison")
    paths = pd.read_csv(root / "results/eolie_refined_choice_paths.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10.7, 3.5), layout="constrained")
    palette = ["#B86837", "#168A87", "#263C50"]
    for name, color in zip(["central_calibration", "minimax_regret"], palette):
        q = paths[paths.selection == name].sort_values("calvo")
        label = {
            "central_calibration": "Chosen for central calibration",
            "minimax_regret": "Chosen for worst-case regret",
            "current_only_minimax": "Best robust current-only rule",
        }[name]
        valid = q[q.feasible]
        axes[0].plot(valid.calvo, valid.excess_loss_percent, marker="o", color=color, label=label)
        axes[1].plot(q.calvo, q.rate_sd, marker="o", color=color, label=label)
        bad = q[~q.feasible]
        if len(bad):
            axes[1].scatter(
                bad.calvo,
                bad.rate_sd,
                marker="x",
                s=80,
                color="#C32525",
                zorder=5,
                label="Violates common rate limit",
            )
    axes[1].axhline(
        paths.rate_sd_cap.iloc[0],
        ls="--",
        color="#555555",
        lw=1,
        label="Common rate-volatility limit",
    )
    axes[0].set_ylabel("Regret vs feasible scenario-specific optimum (%)")
    axes[1].set_ylabel("Rate-level SD (annualized percentage points)")
    for ax in axes:
        ax.set_xlabel("Probability a firm cannot reset its price")
        ax.axvline(0.8, color="#999999", ls=":", lw=1)
    axes[0].set_title("A. Regret where the rate budget is met")
    axes[1].set_title("B. A nominal choice can exceed the budget")
    axes[0].legend(frameon=False, fontsize=7.5)
    axes[1].legend(frameon=False, fontsize=7.2)
    save(fig, root, "eolie_04_robustness")
