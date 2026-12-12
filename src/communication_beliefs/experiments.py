"""Belief experiments with the verified Eo--Lie memory rules.

Experiment E1 (frozen gains): the three rules selected in the baseline
(``results/eolie_memory_design_selected.json``) keep their full-information
coefficients. Their stationary stabilization loss is then recomputed as
beliefs vary. This shows how much of each rule's advantage relies on
people understanding the economy (``lam``) and believing the rate path
(``lam_i``). Retuning under each belief setting is a separate experiment.

Run: ``uv run python -m communication_beliefs.experiments [e1|e2]``
"""

from __future__ import annotations

import json
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from eolie.model import Params, moments

from .model import Beliefs, Rule, solve

ROOT = Path(__file__).resolve().parents[2]
SELECTED = ROOT / "results" / "eolie_memory_design_selected.json"
OUT = ROOT / "results" / "communication"
LABELS = {"current": "current", "rolling": "rolling (13q)", "accumulator": "fading"}


def selected_rules(path: Path = SELECTED) -> dict[str, Rule]:
    """Baseline full-information selections as :class:`Rule` objects."""
    rows = json.loads(path.read_text())["selected"]
    rules = {}
    for r in rows:
        rules[LABELS[r["kind"]]] = Rule(
            kind=r["kind"], rho=float(r["rho"]), k_pi=float(r["k_pi"]), k_x=float(r["k_x"]),
            window=int(r["window"]), decay=float(r["decay"]) if r["kind"] == "accumulator"
            else 11 / 13,
        )
    return rules


def _versus_current(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Add each rule's loss relative to the current-inflation rule at the same beliefs."""
    cur = df.loc[df["rule"] == "current", [*keys, "loss"]].rename(columns={"loss": "_cur"})
    out = df.merge(cur, on=keys, how="left")
    out["gain_vs_current_pct"] = 100 * (out["loss"] / out["_cur"] - 1)
    return out.drop(columns="_cur")


def frozen_grid(lams: np.ndarray, lam_is: np.ndarray, gains: tuple[float, ...],
                rho_b: float = 0.95) -> pd.DataFrame:
    """Loss of each frozen rule on a belief grid; NaN where not determinate."""
    rules = selected_rules()
    rows = []
    for lam, lam_i, g in product(lams, lam_is, gains):
        b = Beliefs(float(lam), float(lam_i), float(g), rho_b)
        for name, rule in rules.items():
            try:
                s = solve(b, rule)
                m = moments(s)
                ok = s.spectral_radius < 1
            except ValueError:
                m, ok = {}, False
            rows.append({"lam": lam, "lam_i": lam_i, "gain": g, "rho_b": rho_b, "rule": name,
                         "determinate": ok, **(m if ok else {"loss": np.nan})})
    df = pd.DataFrame(rows)
    return _versus_current(df, ["lam", "lam_i", "gain"])




# ---------------------------------------------------------------------------
# E2: retune each family under the baseline's common constraints.

def evaluate(beliefs: Beliefs, rule: Rule, p: Params | None = None) -> dict[str, float] | None:
    """Stationary moments, or None if there is no unique stable equilibrium.

    ``p`` overrides the published structural calibration (default) and is used
    only by the structural-uncertainty experiment.
    """
    try:
        s = solve(beliefs, rule) if p is None else solve(beliefs, rule, p)
    except (ValueError, np.linalg.LinAlgError):
        return None
    if s.spectral_radius >= 1:
        return None
    return moments(s)


def tune(beliefs: Beliefs, kind: str, start: Rule, cap: float | None = None,
         window: int = 13,
         extra_seeds: list[list[float]] | None = None,
         p: Params | None = None) -> dict[str, float | str | bool]:
    """Minimize loss over (rho, k_pi, k_x[, decay]) subject to SD(400 i) <= cap.

    Bounds and the rate-volatility cap are the baseline's
    (``eolie.memory_design.IMPACT_BOUNDS`` and ``eolie.tuning.RATE_CAP``). The
    rolling window is held at 13 quarters (the baseline selection). Fading
    memory frees its decay on [0, 1]. Starts: the frozen baseline rule plus a
    small deterministic set, plus any ``extra_seeds`` (parameter vectors in
    the tuner's order). E6 passes the tuned current rule with decay 0, which
    fading memory nests, so fading can never end above current.
    """
    from scipy.optimize import minimize

    from eolie.memory_design import IMPACT_BOUNDS
    from eolie.tuning import RATE_CAP

    cap = RATE_CAP if cap is None else cap
    free_decay = kind == "accumulator"
    bounds = [(0.0, 1.0), *IMPACT_BOUNDS] + ([(0.0, 1.0)] if free_decay else [])
    cache: dict[tuple[float, ...], dict[str, float] | None] = {}

    def rule_of(v: np.ndarray) -> Rule:
        return Rule(kind, float(v[0]), float(v[1]), float(v[2]), window,
                    float(v[3]) if free_decay else 11 / 13)

    def calc(v: np.ndarray) -> dict[str, float] | None:
        key = tuple(np.round(v, 12))
        if key not in cache:
            cache[key] = evaluate(beliefs, rule_of(v), p)
        return cache[key]

    def objective(v: np.ndarray) -> float:
        m = calc(v)
        return m["loss"] if m is not None else 1e8

    def slack(v: np.ndarray) -> float:
        m = calc(v)
        return cap - m["rate_sd"] if m is not None else -1e4

    base = [start.rho, start.k_pi, start.k_x] + ([start.decay] if free_decay else [])
    seeds = [np.array(base)]
    for rho in (0.5, 0.85, 1.0):
        for kpi in (0.2, 0.8, 2.0):
            seeds.append(np.array([rho, kpi, 0.1] + ([0.9] if free_decay else [])))
    seeds += [np.array(x, dtype=float) for x in (extra_seeds or [])]
    best: dict[str, float | str | bool] | None = None
    for x0 in seeds:
        x0 = np.array([np.clip(x, *b) for x, b in zip(x0, bounds, strict=True)])
        opt = minimize(objective, x0, method="SLSQP", bounds=bounds,
                       constraints=[{"type": "ineq", "fun": slack}],
                       options={"ftol": 1e-10, "maxiter": 300})
        # A feasible nested comparator can be better than the SLSQP endpoint
        # when the solver steps slightly back from the volatility boundary.
        for candidate in (x0, opt.x):
            m = calc(candidate)
            if m is None or m["rate_sd"] > cap + 2e-6:
                continue
            if best is None or m["loss"] < float(best["loss"]):
                best = {"kind": kind, "rho": float(candidate[0]), "k_pi": float(candidate[1]),
                        "k_x": float(candidate[2]),
                        "decay": float(candidate[3]) if free_decay else float("nan"),
                        "loss": m["loss"], "rate_sd": m["rate_sd"],
                        "inflation_sd": m["inflation_sd"], "output_gap_sd": m["output_gap_sd"]}
    if best is None:
        raise ValueError(f"No feasible {kind} rule at {beliefs}")
    v = [best["rho"], best["k_pi"], best["k_x"]]
    best["at_bound"] = any(
        min(abs(float(x) - lo), abs(float(x) - hi)) < 1e-5
        for x, (lo, hi) in zip(v, bounds[:3], strict=True)
    )
    best["evaluations"] = len(cache)
    return best


E2_POINTS = (
    [(lam, 1.0) for lam in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.25, 0.0)]
    + [(1.0, li) for li in (0.8, 0.6, 0.4, 0.2)]
    + [(x, x) for x in (0.8, 0.6, 0.4)]
)


def run_e2(gain: float = 0.08, rho_b: float = 0.95) -> pd.DataFrame:
    """Retune all three families at each E2 belief point."""
    rules = selected_rules()
    rows = []
    for lam, lam_i in E2_POINTS:
        b = Beliefs(lam, lam_i, gain, rho_b)
        for name, start in rules.items():
            try:
                r = tune(b, start.kind, start)
                r["feasible"] = True
            except ValueError:
                r = {"kind": start.kind, "loss": float("nan"), "feasible": False}
            rows.append({"lam": lam, "lam_i": lam_i, "gain": gain, "rule": name, **r})
            print(f"lam={lam:.2f} lam_i={lam_i:.2f} {name:14s} loss={r['loss']:.3f}",
                  flush=True)
    df = pd.DataFrame(rows)
    return _versus_current(df, ["lam", "lam_i", "gain"])


def main(argv: list[str] | None = None) -> None:
    """``python -m communication_beliefs.experiments [e1|e2]`` (default: both)."""
    import sys

    which = (argv if argv is not None else sys.argv[1:]) or ["e1", "e2"]
    OUT.mkdir(parents=True, exist_ok=True)
    if "e1" in which:
        grid = np.round(np.linspace(0, 1, 11), 2)
        df = frozen_grid(grid, grid, (0.01, 0.08, 0.25))
        df.to_csv(OUT / "e1_frozen_belief_grid.csv", index=False)
        print(f"E1: wrote {len(df)} rows; determinate share {df.determinate.mean():.3f}")
    if "e2" in which:
        gains = [float(a) for a in which if a.replace(".", "").isdigit()] or [0.08, 0.25]
        for g in gains:
            df = run_e2(gain=g)
            df.to_csv(OUT / f"e2_retuned_gain{g:.2f}.csv", index=False)
            print(f"E2: wrote gain={g}")


if __name__ == "__main__":
    main()
