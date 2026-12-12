"""Propagate structural-parameter uncertainty into the gain from memory.

Run: uv run python scripts/communication_structural_uncertainty.py [--draws 300] [--seed 20261210]

The published calibration gives point values only. Two kinds of uncertainty are
propagated here.

* **Estimated**: the three shock sizes, estimated by maximum likelihood on
  1984Q1-2007Q4 data in ``results/eolie_shock_mix_empirical.json``. Draws come
  from the normal approximation to that estimate in log scale (covariance equal
  to the inverse Hessian).
* **Declared**: parameters the source calibrates without reporting uncertainty.
  Price stickiness is drawn from U(.70, .85), utility curvature from U(1, 3),
  and each shock persistence from its published value plus or minus .05.

For every draw both rules are retuned at three belief settings. The rate cap is
the rate volatility of the source benchmark rule in that draw's economy, which
is how the baseline cap is defined, so a common rescaling of all shocks leaves
the gain unchanged. Writes results/communication/structural_uncertainty.csv and
structural_uncertainty_summary.json (which records the seed).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

from communication_beliefs.experiments import selected_rules, tune
from communication_beliefs.model import Beliefs
from eolie.model import Params, moments, solve

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "communication"
SETTINGS = ((1.0, 1.0), (0.9, 0.9), (0.2, 0.2))
DECLARED = {"calvo": (0.70, 0.85), "sigma": (1.0, 3.0)}
PERSISTENCE_HALF_WIDTH = 0.05


def draw_params(rng: np.random.Generator, n: int, which: str) -> list[Params]:
    """Draw ``n`` parameter sets; ``which`` is 'shocks' or 'all'."""
    fit = json.loads((ROOT / "results" / "eolie_shock_mix_empirical.json").read_text())
    centre = np.log(np.array(fit["fit"]["sd_multipliers"]))
    cov = np.linalg.inv(np.array(fit["identification"]["log_scale_hessian"]))
    base = Params()
    out = []
    for scales in np.exp(rng.multivariate_normal(centre, cov, size=n)):
        changes = {"sd_z": base.sd_z * scales[0], "sd_g": base.sd_g * scales[1],
                   "sd_m": base.sd_m * scales[2]}
        if which == "all":
            for name, (lo, hi) in DECLARED.items():
                changes[name] = float(rng.uniform(lo, hi))
            for name in ("rho_z", "rho_g", "rho_m"):
                value = getattr(base, name) + rng.uniform(-PERSISTENCE_HALF_WIDTH, PERSISTENCE_HALF_WIDTH)
                changes[name] = float(min(value, 0.99))
        out.append(dataclasses.replace(base, **changes))
    return out


def gains(task: tuple[str, int, Params]) -> list[dict]:
    """Retune both rules at every belief setting for one parameter draw."""
    label, index, p = task
    rules = selected_rules()
    rows = []
    try:
        cap = float(moments(solve(p))["rate_sd"])
    except ValueError:
        return [{"set": label, "draw": index, "feasible": False}]
    for lam, lam_i in SETTINGS:
        beliefs = Beliefs(lam, lam_i, 0.08, 0.95)
        row = {"set": label, "draw": index, "lam": lam, "lam_i": lam_i, "cap": cap,
               **{k: getattr(p, k) for k in ("sd_z", "sd_g", "sd_m", "calvo", "sigma",
                                             "rho_z", "rho_g", "rho_m")}}
        try:
            current = tune(beliefs, "current", rules["current"], cap=cap, p=p)
            seed = [[current["rho"], current["k_pi"], current["k_x"], 0.0]]
            fading = tune(beliefs, "accumulator", rules["fading"], cap=cap, extra_seeds=seed, p=p)
        except ValueError:
            rows.append({**row, "feasible": False})
            continue
        loss_c, loss_f = float(current["loss"]), float(fading["loss"])
        rows.append({**row, "feasible": True, "current_loss": loss_c, "fading_loss": loss_f,
                     "gain_pct": 100 * (loss_c - loss_f) / loss_c, "decay": fading["decay"],
                     "fading_rho": fading["rho"]})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draws", type=int, default=300)
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    rng = np.random.default_rng(args.seed)
    base = Params()
    fit = json.loads((ROOT / "results" / "eolie_shock_mix_empirical.json").read_text())
    m = fit["fit"]["sd_multipliers"]
    point = dataclasses.replace(base, sd_z=base.sd_z * m[0], sd_g=base.sd_g * m[1], sd_m=base.sd_m * m[2])
    tasks = [("published", 0, base), ("estimated_point", 0, point)]
    tasks += [("shocks", i, p) for i, p in enumerate(draw_params(rng, args.draws, "shocks"))]
    tasks += [("all", i, p) for i, p in enumerate(draw_params(rng, args.draws, "all"))]
    with get_context("spawn").Pool(args.workers) as pool:
        rows = [r for chunk in pool.imap(gains, tasks, chunksize=4) for r in chunk]
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / "structural_uncertainty.csv", index=False, float_format="%.6f")
    ok = frame[frame.feasible.astype(bool)]
    summary = {"seed": args.seed, "draws": args.draws, "declared_ranges": DECLARED,
               "persistence_half_width": PERSISTENCE_HALF_WIDTH, "settings": {}}
    for (label, lam, lam_i), g in ok.groupby(["set", "lam", "lam_i"]):
        q = g.gain_pct.quantile([0.05, 0.5, 0.95])
        summary["settings"][f"{label}|{lam}|{lam_i}"] = {
            "n": int(len(g)), "median": float(q[0.5]), "p05": float(q[0.05]), "p95": float(q[0.95]),
            "min": float(g.gain_pct.min()), "max": float(g.gain_pct.max())}
    (OUT / "structural_uncertainty_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary["settings"], indent=1))
    print("infeasible rows:", int((~frame.feasible.astype(bool)).sum()))


if __name__ == "__main__":
    main()
