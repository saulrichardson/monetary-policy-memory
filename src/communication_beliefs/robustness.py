"""Robustness of the E2 conclusions.

R1  Robust rules: one coefficient set per family chosen to minimize the
    average loss over a declared belief range. The baseline rate-SD cap
    must hold at every point. Rules are then compared with point-optimal
    rules (regret), in the spirit of BGR Section 5.2.
R2  Learner persistence: the E2 lambda sweep (lam_i = 1) repeated with
    rho_b in {0.90, 0.99}.
R3  Rolling window: the window is re-optimized over 1..24 quarters, so the
    fixed 13-quarter window does not handicap the rolling family.

Run: ``uv run python -m communication_beliefs.robustness [r1] [r2] [r3]``
"""

from __future__ import annotations

import sys
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from eolie.memory_design import IMPACT_BOUNDS
from eolie.tuning import RATE_CAP

from .experiments import OUT, evaluate, selected_rules, tune
from .model import Beliefs, Rule

ROBUST_RANGE = tuple(
    Beliefs(lam, lam_i, g, 0.95)
    for lam, lam_i, g in product((0.6, 0.8, 1.0), (0.6, 0.8, 1.0), (0.08, 0.25))
)
KINDS = {"current": "current", "rolling (13q)": "rolling", "fading": "accumulator"}


def robust_tune(kind: str, grid: tuple[Beliefs, ...] = ROBUST_RANGE,
                window: int = 13) -> dict[str, float]:
    """Minimize mean loss over ``grid`` subject to the cap at every point."""
    free_decay = kind == "accumulator"
    bounds = [(0.0, 1.0), *IMPACT_BOUNDS] + ([(0.0, 1.0)] if free_decay else [])
    cache: dict[tuple[float, ...], tuple[float, float]] = {}

    def calc(v: np.ndarray) -> tuple[float, float]:
        key = tuple(np.round(v, 10))
        if key not in cache:
            rule = Rule(kind, float(v[0]), float(v[1]), float(v[2]), window,
                        float(v[3]) if free_decay else 11 / 13)
            ms = [evaluate(b, rule) for b in grid]
            if any(m is None for m in ms):
                cache[key] = (1e8, -1e4)
            else:
                cache[key] = (float(np.mean([m["loss"] for m in ms if m])),
                              RATE_CAP - max(m["rate_sd"] for m in ms if m))
        return cache[key]

    seeds = [np.array([r, k, 0.1] + ([d] if free_decay else []))
             for r in (0.85, 1.0) for k in (0.2, 0.6)
             for d in ((0.6, 0.9) if free_decay else (0,))]
    seeds = [s[: len(bounds)] for s in seeds]
    best: dict[str, float] | None = None
    for x0 in seeds:
        opt = minimize(lambda v: calc(v)[0], x0, method="SLSQP", bounds=bounds,
                       constraints=[{"type": "ineq", "fun": lambda v: calc(v)[1]}],
                       options={"ftol": 1e-10, "maxiter": 200})
        loss, slack = calc(opt.x)
        if slack < -2e-6 or loss >= 1e8:
            continue
        if best is None or loss < best["mean_loss"]:
            best = {"rho": float(opt.x[0]), "k_pi": float(opt.x[1]), "k_x": float(opt.x[2]),
                    "decay": float(opt.x[3]) if free_decay else float("nan"),
                    "mean_loss": loss, "min_slack": slack}
    if best is None:
        raise ValueError(f"No robust feasible {kind} rule")
    return best


def run_r1() -> pd.DataFrame:
    rows = []
    robust: dict[str, dict[str, float] | None] = {}
    for name, kind in KINDS.items():
        try:
            robust[name] = robust_tune(kind)
        except ValueError:
            robust[name] = None
        print(f"R1 robust {name}: {robust[name]}", flush=True)
    for b in ROBUST_RANGE:
        for name, kind in KINDS.items():
            r = robust[name]
            if r is None:
                rows.append({"lam": b.lam, "lam_i": b.lam_i, "gain": b.gain, "rule": name,
                             "robust_loss": np.nan, "point_optimal_loss": np.nan,
                             "robust_feasible": False})
                continue
            rule = Rule(kind, r["rho"], r["k_pi"], r["k_x"], 13,
                        r["decay"] if kind == "accumulator" else 11 / 13)
            m = evaluate(b, rule)
            opt = tune(b, kind, rule)
            rows.append({"lam": b.lam, "lam_i": b.lam_i, "gain": b.gain, "rule": name,
                         "robust_loss": m["loss"] if m else np.nan,
                         "point_optimal_loss": opt["loss"],
                         "robust_rho": r["rho"], "robust_k_pi": r["k_pi"],
                         "robust_k_x": r["k_x"], "robust_decay": r["decay"],
                         "robust_feasible": True})
    df = pd.DataFrame(rows)
    df["regret_pct"] = 100 * (df["robust_loss"] / df["point_optimal_loss"] - 1)
    cur = df[df.rule == "current"].set_index(["lam", "lam_i", "gain"])["robust_loss"]
    df = df.join(cur.rename("current_robust_loss"), on=["lam", "lam_i", "gain"])
    df["robust_vs_robust_current_pct"] = 100 * (df["robust_loss"] / df["current_robust_loss"] - 1)
    return df


def run_r2() -> pd.DataFrame:
    rules = selected_rules()
    rows = []
    for rho_b in (0.90, 0.99):
        for lam in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0):
            b = Beliefs(lam, 1.0, 0.08, rho_b)
            for name, start in rules.items():
                try:
                    r = tune(b, start.kind, start)
                except ValueError:
                    r = {"loss": np.nan}
                rows.append({"rho_b": rho_b, "lam": lam, "lam_i": 1.0, "gain": 0.08,
                             "rule": name, **r})
            print(f"R2 rho_b={rho_b} lam={lam} done", flush=True)
    df = pd.DataFrame(rows)
    cur = df[df.rule == "current"].set_index(["rho_b", "lam"])["loss"]
    df = df.join(cur.rename("current_loss"), on=["rho_b", "lam"])
    df["gain_vs_current_pct"] = 100 * (df["loss"] / df["current_loss"] - 1)
    return df


def run_r3() -> pd.DataFrame:
    start = selected_rules()["rolling (13q)"]
    rows = []
    for lam in (1.0, 0.8, 0.6):
        b = Beliefs(lam, 1.0, 0.08, 0.95)
        for w in range(1, 25):
            try:
                r = tune(b, "rolling", start, window=w)
            except ValueError:
                r = {"loss": np.nan}
            rows.append({"lam": lam, "window": w, **r})
        print(f"R3 lam={lam} done", flush=True)
    return pd.DataFrame(rows)


def main() -> None:
    which = sys.argv[1:] or ["r1", "r2", "r3"]
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = (("r1", run_r1, "r1_robust_rules.csv"), ("r2", run_r2, "r2_rho_b_sensitivity.csv"),
            ("r3", run_r3, "r3_rolling_window.csv"))
    for key, fn, fname in jobs:
        if key in which:
            fn().to_csv(OUT / fname, index=False)


if __name__ == "__main__":
    main()
