"""Exact conditional rate exposure and a set of compatible GE policy designs.

No LLM accuracy is mapped into a population parameter. Conditional kernels hold
future inflation/output and the observed current rate fixed. GE sweeps solve
separate economies under known policies, NOT a heterogeneous-beliefs equilibrium.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from eolie.model import Params, moments

from .model import Beliefs, Rule, solve

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/communication/interpretation"


def exposure(beta, rho, delta, horizon=None):
    """Discounted future-rate sensitivity per unit k_pi*m_0, t=1 onward."""
    if not 0 < beta < 1 or not 0 <= rho <= 1 or not 0 <= delta <= 1:
        raise ValueError("invalid discount or persistence")
    if horizon is None:
        return beta * delta / ((1 - beta * rho) * (1 - beta * delta))
    rate = 0.0
    value = 0.0
    for t in range(1, horizon + 1):
        rate = rho * rate + delta**t
        value += beta**t * rate
    return value


def run():
    beta = Params().beta
    rows = []
    for rho in [0.0, 0.5, 0.8, 0.95, 1.0]:
        for delta in [0.0, 0.4, 0.7, 0.8, 0.9, 0.95, 0.99]:
            for h in [20, 40, 80, None]:
                rows.append(
                    dict(
                        rho=rho,
                        delta=delta,
                        horizon="infinite" if h is None else str(h),
                        exposure=exposure(beta, rho, delta, h),
                    )
                )
    pd.DataFrame(rows).to_csv(OUT / "conditional_exposure.csv", index=False)
    surface = pd.read_csv(ROOT / "results/communication/e6_belief_surface_gain0.08.csv")
    ref = surface.query('lam == 1 and lam_i == 1 and rule == "fading"').iloc[0]
    cur = surface.query('lam == 1 and lam_i == 1 and rule == "current"').iloc[0]
    # Predeclared decay grid includes boundary reference and the no-memory nested case.
    decays = sorted(set([0.0, 0.25, 0.5, 0.7, 0.8, 0.9, 0.95, 0.97, 0.99, float(ref.decay), 1.0]))
    paths = []
    ge = []
    for decay in decays:
        rule = Rule("accumulator", float(ref.rho), float(ref.k_pi), float(ref.k_x), decay=decay)
        try:
            sol = solve(Beliefs(), rule)
        except ValueError:
            ge.append(dict(decay=decay, stable=False))
            continue
        m = moments(sol)
        ge.append(
            dict(
                decay=decay,
                stable=True,
                **m,
                rate_cap_ok=m["rate_sd"] <= float(cur.rate_sd) + 1e-6,
                gain_vs_tuned_current=100 * (1 - m["loss"] / float(cur.loss)),
                residual=sol.residual,
            )
        )
        # One innovation to the markup shock, in the source calibration's units.
        state = sol.B[:, 2].copy()
        for t in range(80):
            pi, x, i = sol.H @ state
            paths.append(
                dict(decay=decay, quarter=t, inflation=400 * pi, output_gap=100 * x, rate=400 * i)
            )
            state = sol.T @ state
    pd.DataFrame(ge).to_csv(OUT / "compatible_policy_designs.csv", index=False)
    pd.DataFrame(paths).to_csv(OUT / "compatible_policy_paths.csv", index=False)
    check = max(
        abs(exposure(beta, r, d) - exposure(beta, r, d, 10000))
        for r in [0, 0.8, 1]
        for d in [0, 0.5, 0.99, 1]
    )
    (OUT / "exposure_validation.json").write_text(
        json.dumps(
            {
                "closed_form_vs_10000_quarters_max_error": check,
                "beta": beta,
                "reference": ref.to_dict(),
                "interpretation": "Conditional exposure is not a GE causal effect. GE rows are separate known-policy equilibria, with fixed gains and variable decay; rate-cap failures are reported, never silently excluded.",
            },
            indent=2,
        )
    )
    print(pd.DataFrame(ge).to_string(index=False))
    print("series error", check)


if __name__ == "__main__":
    run()
