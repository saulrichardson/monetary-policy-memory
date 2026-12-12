"""E6 and Stage D: the full belief surface, and where published evidence puts us.

E2 retuned the policy families on a sparse set of belief points (an edge at
lambda_i = 1, an edge at lambda = 1, and a diagonal). Published survey and
laboratory evidence (``docs/communication/STAGE_D_EVIDENCE.md``) points to the
interior: low lambda together with low lambda_i for households. E6 therefore
retunes the current and fading families on the full 11 x 11 grid of
(lambda, lambda_i) in steps of 0.1, for both learning gains, under the
baseline's rate-volatility cap. Rolling windows are omitted: R3 showed a
re-optimized window trails fading at every point checked.

The Stage D read-out then reports memory's value over *declared* evidence
regions. The regions are ranges chosen from the evidence note before the
surface was run (one probe point, (0.2, 0.2), had been computed to time the
tuner). They are not estimates, and lambda/lambda_i are mixture weights
of a representative decision maker, not measured population shares.

Run: ``uv run python -m communication_beliefs.bounds``
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .experiments import OUT, selected_rules, tune
from .model import Beliefs

GRID = np.round(np.linspace(0.0, 1.0, 11), 2)
FAMILIES = ("current", "fading")

# Declared before running E6 (see STAGE_D_EVIDENCE.md, section "Declared regions").
REGIONS: dict[str, dict[str, tuple[float, float]]] = {
    "households (surveys, lab without projections)": {"lam": (0.0, 0.3), "lam_i": (0.0, 0.3)},
    "told directly / lab with outcome projections": {"lam": (0.3, 0.6), "lam_i": (0.0, 0.3)},
    "professional forecasters and markets": {"lam": (0.8, 1.0), "lam_i": (0.8, 1.0)},
    "baseline rational-expectations benchmark": {"lam": (1.0, 1.0), "lam_i": (1.0, 1.0)},
}


def run_e6(gain: float, rho_b: float = 0.95) -> pd.DataFrame:
    rules = selected_rules()
    rows: list[dict[str, Any]] = []
    for lam in GRID:
        for lam_i in GRID:
            b = Beliefs(float(lam), float(lam_i), gain, rho_b)
            nested: list[list[float]] = []
            for name in FAMILIES:  # current first: its optimum seeds fading
                start = rules[name]
                try:
                    r: dict[str, Any] = dict(tune(b, start.kind, start,
                                                  extra_seeds=nested or None))
                    r["feasible"] = True
                except ValueError:
                    r = {"kind": start.kind, "loss": float("nan"), "feasible": False}
                if name == "current" and r["feasible"]:
                    # Fading with decay 0 is exactly this rule.
                    nested = [[r["rho"], r["k_pi"], r["k_x"], 0.0]]
                rows.append({"lam": float(lam), "lam_i": float(lam_i), "gain": gain,
                             "rule": name, **r})
        print(f"E6 gain={gain} lam={lam:.1f} done", flush=True)
    return pd.DataFrame(rows)


def surface(df: pd.DataFrame) -> pd.DataFrame:
    """Fading's loss relative to current (%), one row per belief point."""
    full = pd.MultiIndex.from_product([GRID, GRID], names=["lam", "lam_i"])
    p = (df.pivot_table(index=["lam", "lam_i"], columns="rule", values="loss", dropna=False)
         .reindex(full))  # keep points where neither rule is feasible
    out = pd.DataFrame({"current_loss": p["current"], "fading_loss": p["fading"]})
    out["fading_vs_current_pct"] = 100 * (out.fading_loss / out.current_loss - 1)
    fad = df[df.rule == "fading"].set_index(["lam", "lam_i"])
    for k in ("rho", "k_pi", "k_x", "decay", "at_bound"):
        out[f"fading_{k}"] = fad[k]
    return out.reset_index()


def region_readout(surf: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, box in REGIONS.items():
        sel = surf[surf.lam.between(*box["lam"]) & surf.lam_i.between(*box["lam_i"])]
        v = sel.fading_vs_current_pct
        rows.append({
            "region": name, "lam": f"{box['lam'][0]}-{box['lam'][1]}",
            "lam_i": f"{box['lam_i'][0]}-{box['lam_i'][1]}", "points": len(sel),
            "current_feasible": int(sel.current_loss.notna().sum()),
            "fading_feasible": int(sel.fading_loss.notna().sum()),
            "feasible_points": int(v.notna().sum()),
            "fading_vs_current_min_pct": v.min(), "median_pct": v.median(),
            "max_pct": v.max(),
            "current_loss_median": sel.current_loss.median(),
        })
    return pd.DataFrame(rows)


CHECK_POINTS = ((0.5, 0.6), (0.3, 0.7), (0.8, 0.5), (0.0, 0.6), (0.5, 0.4), (1.0, 1.0))
CHECK_DECAYS = (0.0, 0.2, 0.4, 0.6, 0.75, 0.85, 0.9, 0.95, 0.98, 1.0)


def grid_check(gain: float = 0.08, rho_b: float = 0.95) -> pd.DataFrame:
    """Decay profile, independent of the four-parameter tuner.

    For each check point and fixed decay level, minimize loss over
    (rho, k_pi, k_x) under the rate-volatility cap with SLSQP. Starts: the best
    point of a coarse grid at that decay, the tuned current rule, and the tuned
    fading rule. Tests whether the tuned surface's decay = 0 band is a tuner
    artifact: if a decay > 0 profile point beats the tuned fading loss, the
    tuner missed it.
    """
    from scipy.optimize import minimize

    from eolie.memory_design import IMPACT_BOUNDS
    from eolie.tuning import RATE_CAP

    from .experiments import evaluate
    from .model import Rule

    tuned = pd.read_csv(OUT / f"e6_belief_surface_gain{gain:.2f}.csv")
    bounds = [(0.0, 1.0), *IMPACT_BOUNDS]
    rhos = np.linspace(0.0, 1.0, 11)
    kpis = np.unique(np.r_[np.geomspace(0.01, IMPACT_BOUNDS[0][1], 20), 0.0001])
    kxs = np.linspace(*IMPACT_BOUNDS[1], 7)
    rows = []
    for lam, lam_i in CHECK_POINTS:
        b = Beliefs(lam, lam_i, gain, rho_b)
        here = tuned[(tuned.lam == lam) & (tuned.lam_i == lam_i)].set_index("rule")
        for d in CHECK_DECAYS:
            cache: dict[tuple[float, ...], dict[str, float] | None] = {}

            def calc(v: np.ndarray, d: float = d) -> dict[str, float] | None:
                key = tuple(np.round(v, 12))
                if key not in cache:
                    cache[key] = evaluate(b, Rule("accumulator", *map(float, v), 13, d))
                return cache[key]

            grid_best, grid_loss = None, np.inf
            for rho in rhos:
                for kpi in kpis:
                    for kx in kxs:
                        m = calc(np.array([rho, kpi, kx]))
                        if m is not None and m["rate_sd"] <= RATE_CAP and m["loss"] < grid_loss:
                            grid_best, grid_loss = np.array([rho, kpi, kx]), m["loss"]
            seeds = [grid_best] if grid_best is not None else []
            for name in ("current", "fading"):
                if name in here.index and bool(here.loc[name, "feasible"]):
                    seeds.append(here.loc[name, ["rho", "k_pi", "k_x"]].to_numpy(float))
            best = (np.inf, np.nan, np.nan, np.nan)
            for x0 in seeds:
                opt = minimize(
                    lambda v: (m := calc(v)) and m["loss"] or 1e8, x0, method="SLSQP",
                    bounds=bounds,
                    constraints=[{"type": "ineq",
                                  "fun": lambda v: RATE_CAP - m["rate_sd"]
                                  if (m := calc(v)) is not None else -1e4}],
                    options={"ftol": 1e-10, "maxiter": 300})
                m = calc(opt.x)
                if m is not None and m["rate_sd"] <= RATE_CAP + 2e-6 and m["loss"] < best[0]:
                    best = (m["loss"], *opt.x)
            rows.append({"lam": lam, "lam_i": lam_i, "gain": gain, "decay": d,
                         "grid_loss": grid_loss, "profile_loss": best[0], "rho": best[1],
                         "k_pi": best[2], "k_x": best[3]})
        print(f"profile check ({lam}, {lam_i}) done", flush=True)
    return pd.DataFrame(rows)


CAP_MULTIPLES = (1.5, 2.0)


def _min_rate_sd(b: Beliefs, kind: str) -> float:
    """Smallest rate volatility any stable rule of this family achieves."""
    from scipy.optimize import minimize

    from eolie.memory_design import IMPACT_BOUNDS

    from .experiments import evaluate
    from .model import Rule

    free = kind == "accumulator"
    bounds = [(0.0, 1.0), *IMPACT_BOUNDS] + ([(0.0, 1.0)] if free else [])

    def sd(v: np.ndarray) -> float:
        m = evaluate(b, Rule(kind, *map(float, v[:3]), 13, float(v[3]) if free else 11 / 13))
        return m["rate_sd"] if m is not None else 1e3

    best = np.inf
    for rho in (0.0, 0.5, 1.0):
        for kpi in (0.05, 0.3, 1.5):
            x0 = np.array([rho, kpi, 0.1] + ([0.5] if free else []))
            opt = minimize(sd, x0, method="Nelder-Mead",
                           options={"xatol": 1e-6, "fatol": 1e-8, "maxiter": 2000})
            x = np.array([np.clip(v, *bd) for v, bd in zip(opt.x, bounds, strict=True)])
            best = min(best, sd(x))
    return float(best)


def _cap_point(args: tuple[float, float, float]) -> list[dict[str, Any]]:
    from eolie.tuning import RATE_CAP

    lam, lam_i, gain = args
    b = Beliefs(lam, lam_i, gain, 0.95)
    rules = selected_rules()
    rows: list[dict[str, Any]] = []
    for mult in CAP_MULTIPLES:
        nested: list[list[float]] = []
        for name in FAMILIES:
            start = rules[name]
            try:
                r: dict[str, Any] = dict(tune(b, start.kind, start, cap=mult * RATE_CAP,
                                              extra_seeds=nested or None))
                r["feasible"] = True
            except ValueError:
                r = {"kind": start.kind, "loss": float("nan"), "feasible": False}
            if name == "current" and r["feasible"]:
                nested = [[r["rho"], r["k_pi"], r["k_x"], 0.0]]
            rows.append({"lam": lam, "lam_i": lam_i, "gain": gain, "cap_multiple": mult,
                         "rule": name, **r})
    for name in FAMILIES:
        rows.append({"lam": lam, "lam_i": lam_i, "gain": gain, "cap_multiple": float("nan"),
                     "rule": name, "min_rate_sd_over_cap":
                     _min_rate_sd(b, rules[name].kind) / RATE_CAP})
    return rows


def cap_sensitivity(gain: float = 0.25, workers: int = 6) -> pd.DataFrame:
    """Is the fast-learning infeasibility at low beliefs an artifact of the cap?

    At every point of the households and told-directly regions where E6 found
    no rule under the baseline cap, report (i) the smallest rate volatility any
    stable rule reaches, as a multiple of the cap, and (ii) the tuned current
    and fading rules under caps relaxed to CAP_MULTIPLES times the baseline.
    Losses under a relaxed cap are not comparable with capped losses; only the
    fading-vs-current comparison at the same cap is.
    """
    from multiprocessing import get_context

    e6 = pd.read_csv(OUT / f"e6_belief_surface_gain{gain:.2f}.csv")
    feas = e6.pivot_table(index=["lam", "lam_i"], columns="rule", values="feasible",
                          aggfunc="first").astype(bool)
    pts = []
    for lam, lam_i in feas[~feas.all(axis=1)].index:
        in_region = any(lam_i <= 0.3 and lo <= lam <= hi for lo, hi in ((0.0, 0.3), (0.3, 0.6)))
        if in_region:
            pts.append((float(lam), float(lam_i), gain))
    with get_context("spawn").Pool(workers) as pool:
        out = pool.map(_cap_point, pts)
    return pd.DataFrame([r for rows in out for r in rows])


def main() -> None:
    for gain in (0.08, 0.25):
        df = run_e6(gain)
        df.to_csv(OUT / f"e6_belief_surface_gain{gain:.2f}.csv", index=False)
        surf = surface(df)
        surf.to_csv(OUT / f"e6_surface_summary_gain{gain:.2f}.csv", index=False)
        read = region_readout(surf)
        read.to_csv(OUT / f"stage_d_regions_gain{gain:.2f}.csv", index=False)
        print(read.round(2).to_string(), flush=True)


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["summarize"]:  # rebuild summaries from saved tuning output
        for gain in (0.08, 0.25):
            surf = surface(pd.read_csv(OUT / f"e6_belief_surface_gain{gain:.2f}.csv"))
            surf.to_csv(OUT / f"e6_surface_summary_gain{gain:.2f}.csv", index=False)
            read = region_readout(surf)
            read.to_csv(OUT / f"stage_d_regions_gain{gain:.2f}.csv", index=False)
            print(read.round(2).to_string())
    elif sys.argv[1:] == ["cap-check"]:
        cap_sensitivity().to_csv(OUT / "e6_cap_sensitivity_gain0.25.csv", index=False)
    elif sys.argv[1:] == ["grid-check"]:
        grid_check().to_csv(OUT / "e6_decay_profile_gain0.08.csv", index=False)
    else:
        main()
