"""Why raising understanding alone can raise the loss.

Run: uv run python scripts/communication_understanding_check.py
Holds the current rule tuned at (lam, lam_i) = (.2, .2) fixed and raises lam with
lam_i = .2. Writes results/communication/understanding_check.csv: the volatilities
where a unique bounded solution exists, and a flag where it does not.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from communication_beliefs.model import Beliefs, Rule, solve

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results" / "communication"


def main() -> None:
    surface = pd.read_csv(R / "e6_belief_surface_gain0.08.csv")
    row = surface[(surface.lam.round(2) == 0.2) & (surface.lam_i.round(2) == 0.2)
                  & (surface.rule == "current")].iloc[0]
    rule = Rule(kind="current", rho=row.rho, k_pi=row.k_pi, k_x=row.k_x)
    scale = np.array([400.0, 100.0, 400.0])
    rows = []
    for lam in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        try:
            sol = solve(Beliefs(lam, 0.2, 0.08, 0.95), rule)
        except ValueError:
            rows.append({"lam": lam, "unique_solution": False})
            continue
        sd = scale * np.sqrt(np.diag(sol.H @ sol.cov @ sol.H.T))
        rows.append({"lam": lam, "unique_solution": True, "inflation_sd": sd[0],
                     "output_gap_sd": sd[1], "rate_sd": sd[2],
                     "loss": sd[0] ** 2 + sd[1] ** 2 + 0.02 * sd[2] ** 2})
    out = R / "understanding_check.csv"
    pd.DataFrame(rows).to_csv(out, index=False, float_format="%.6f")
    print(out)


if __name__ == "__main__":
    main()
