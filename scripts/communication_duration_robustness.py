"""Check duration sensitivity at three pre-existing belief settings; no retuning."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from communication_beliefs.model import Beliefs, Rule, solve
from eolie.model import moments

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/communication/interpretation"
rows = []
roots = []
for g in [0.08, 0.25]:
    surface = pd.read_csv(ROOT / f"results/communication/e6_belief_surface_gain{g}.csv")
    for lam, li in [(1.0, 1.0), (0.8, 0.8), (0.2, 0.2)]:
        subset = surface[(surface.lam == lam) & (surface.lam_i == li)]
        ref = subset[subset.rule == "fading"].iloc[0]
        cur = subset[subset.rule == "current"].iloc[0]
        if not bool(ref.feasible) or not bool(cur.feasible):
            continue

        def score(d):
            s = solve(Beliefs(lam, li, g), Rule("accumulator", ref.rho, ref.k_pi, ref.k_x, decay=d))
            return moments(s)

        grid = sorted(set(np.linspace(0, 1, 101).tolist() + [float(ref.decay)]))
        prior = None
        for d in grid:
            try:
                m = score(d)
            except ValueError:
                continue
            row = dict(
                lam=lam,
                lam_i=li,
                gain=g,
                decay=d,
                reference_decay=ref.decay,
                current_loss=cur.loss,
                **m,
                rate_cap_ok=m["rate_sd"] <= 3.13269172885 + 1e-6,
            )
            rows.append(row)
            diff = m["loss"] - cur.loss
            if prior is not None and prior[1] * diff < 0:
                root = brentq(lambda v: score(v)["loss"] - cur.loss, prior[0], d)
                roots.append(dict(lam=lam, lam_i=li, gain=g, breakeven_decay=root, **score(root)))
            prior = (d, diff)
pd.DataFrame(rows).to_csv(OUT / "duration_robustness.csv", index=False)
pd.DataFrame(roots).to_csv(OUT / "duration_breakevens.csv", index=False)
print(pd.DataFrame(roots).to_string(index=False))
