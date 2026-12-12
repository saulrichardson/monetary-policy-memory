"""Impulse responses to a markup shock under the tuned current and fading rules.

Run: uv run python scripts/communication_impulse_example.py
Reads results/communication/e6_belief_surface_gain0.08.csv (tuned rules); writes
results/communication/impulse_example.csv. The responses are checked against the
stored stationary standard deviations: summing squared responses over all three
shocks and all horizons must reproduce them.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from communication_beliefs.model import Beliefs, Rule, solve

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results" / "communication"
SETTINGS = [(1.0, 1.0), (1.0, 0.2), (0.2, 0.2)]
QUARTERS = list(range(25))
HORIZON = 600


def responses(row: pd.Series) -> np.ndarray:
    """Annualized inflation, output gap (%) and annualized rate by shock and quarter."""
    decay = row.decay if row.kind == "accumulator" else 11 / 13
    rule = Rule(kind=row.kind, rho=row.rho, k_pi=row.k_pi, k_x=row.k_x, decay=decay)
    sol = solve(Beliefs(row.lam, row.lam_i, 0.08, 0.95), rule)
    scale = np.array([400.0, 100.0, 400.0])
    out = np.empty((3, HORIZON, 3))
    for k in range(3):
        state = sol.B[:, k].copy()
        for t in range(HORIZON):
            out[k, t] = scale * (sol.H @ state)
            state = sol.T @ state
    return out


def main() -> None:
    surface = pd.read_csv(R / "e6_belief_surface_gain0.08.csv")
    rows = []
    for lam, lam_i in SETTINGS:
        for name in ("current", "fading"):
            row = surface[(surface.lam.round(2) == lam) & (surface.lam_i.round(2) == lam_i)
                          & (surface.rule == name)].iloc[0]
            resp = responses(row)
            implied = np.sqrt((resp**2).sum(axis=(0, 1)))
            stored = np.array([row.inflation_sd, row.output_gap_sd, row.rate_sd])
            if not np.allclose(implied, stored, atol=1e-6):
                raise ValueError(f"responses do not reproduce stored moments at {(lam, lam_i, name)}")
            for q in QUARTERS:
                infl, gap, rate = resp[2, q]  # shock 2 is the markup shock
                rows.append({"lam": lam, "lam_i": lam_i, "rule": name, "quarter": q,
                             "inflation": infl, "output_gap": gap, "rate": rate})
    out = R / "impulse_example.csv"
    pd.DataFrame(rows).to_csv(out, index=False, float_format="%.6f")
    print(out)


if __name__ == "__main__":
    main()
