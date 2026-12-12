"""Consolidated model-side figure for the communication-beliefs results note.

Run: uv run python scripts/communication_core_figure.py
Reads results/communication/*.csv; writes figures/communication/core_model_results.png.
"""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results" / "communication"


def main() -> None:
    fig, ax = plt.subplots(2, 2, figsize=(12, 8.5), constrained_layout=True)
    # A: value of memory vs understanding (E2, retuned) with optimal decay.
    a = ax[0, 0]
    for g, c in ((0.08, "C0"), (0.25, "C3")):
        d = pd.read_csv(R / f"e2_retuned_gain{g:.2f}.csv")
        f = d[(d.lam_i == 1) & (d.rule == "fading")].sort_values("lam")
        a.plot(f.lam, f.gain_vs_current_pct, "-o", ms=3, color=c, label=f"fading vs current, g={g}")
    a2 = a.twinx()
    d = pd.read_csv(R / "e2_retuned_gain0.08.csv")
    f = d[(d.lam_i == 1) & (d.rule == "fading")].sort_values("lam")
    a2.plot(f.lam, f.decay, "--s", ms=3, color="gray", label="optimal decay (g=.08)")
    a2.plot([0, 1], [0, 1], ":", color="lightgray")
    a2.set_ylabel("optimal fading decay", color="gray")
    a.axhline(0, color="k", lw=0.8)
    a.set(xlabel="λ: model-consistent share (λᵢ = 1)", ylabel="stationary loss vs current rule (%)",
          title="A. Memory pays only with understanding (E2, retuned)")
    a.legend(fontsize=8, loc="lower left")
    # B: break-even hazard (E3).
    b = ax[0, 1]
    be = pd.read_csv(R / "e3_breakeven_hazard.csv")
    be = be[be.rule == "fading"]
    labels = [f"λ={r.lam:g}\nλᵢ={r.lam_i:g}" for r in be.itertuples()]
    b.bar(range(len(be)), 100 * be.breakeven_hazard,
          color=["k" if li == 1 else "C3" for li in be.lam_i])
    b.set_xticks(range(len(be)), labels, fontsize=8)
    b.set(ylabel="break-even quarterly abandonment hazard (%)",
          title="B. Break-even regime doubt (E3, fading)")
    # C: floor episodes vs lam_i (E4, shadow, lam = 1).
    c = ax[1, 0]
    e4 = pd.read_csv(R / "e4_floor_episodes_gain0.08.csv")
    e4 = e4[(e4.depth == 8) & (e4.inheritance == "shadow") & np.isclose(e4.lam, 1.0)]
    for rule, col in (("current", "C7"), ("fading", "C0"), ("rolling (13q)", "C1")):
        r = e4[(e4.rule == rule) & (e4.status == "converged")].sort_values("lam_i")
        c.plot(r.lam_i, r.loss, "-o", ms=3, color=col, label=rule)
    c.set_yscale("log")
    c.set_ylim(30, 3000)
    c.annotate("rolling at λᵢ=.2 off scale (≈5×10⁵)", (0.2, 2500), fontsize=7, color="C1")
    c.axvspan(0.15, 0.5, color="r", alpha=0.07, label="|gap| or |π| > 10 region")
    c.set(xlabel="λᵢ: weight on announced rate path (λ = 1)",
          ylabel="80-quarter episode loss (8 pp decline)",
          title="C. At the floor, belief in the rate path is decisive (E4)")
    c.legend(fontsize=8)
    # D: compounding of doubt and disbelief (E5).
    dd = ax[1, 1]
    e5 = pd.read_csv(R / "e5_floor_credibility_gain0.08.csv")
    e5 = e5[(e5.status == "converged") & (e5.inheritance == "shadow") & (e5.rule == "geometric")
            & np.isclose(e5.lam, 1.0) & (e5.depth == 8)]
    for li, col in ((1.0, "k"), (0.9, "C0"), (0.8, "C3")):
        r = e5[np.isclose(e5.lam_i, li)].sort_values("hazard")
        base = r[r.hazard == 0].expected_loss.iloc[0]
        dd.plot(100 * r.hazard, r.expected_loss / base, "-o", ms=3, color=col, label=f"λᵢ={li:g}")
    dd.set(xlabel="quarterly abandonment hazard h (%)",
           ylabel="expected episode loss relative to h = 0",
           title="D. Regime doubt and disbelief compound at the floor (E5)")
    dd.legend(fontsize=8)
    fig.suptitle("Policy memory under heterogeneous understanding and trust: model results "
                 "(Eo–Lie economy with Brassil–Gibbs–Ryan beliefs)", fontsize=11)
    out = ROOT / "figures" / "communication" / "core_model_results.png"
    fig.savefig(out, dpi=150)
    print(out)


if __name__ == "__main__":
    main()
