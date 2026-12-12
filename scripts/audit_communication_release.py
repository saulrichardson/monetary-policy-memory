"""Re-solve saved policies and check numerical/reporting invariants for release."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from communication_beliefs.model import Beliefs, Rule, solve
from eolie.model import moments

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = 0
    max_error = 0.0
    for gain in [0.08, 0.25]:
        data = pd.read_csv(ROOT / f"results/communication/e6_belief_surface_gain{gain}.csv")
        assert len(data) == 242 and not data.duplicated(["lam", "lam_i", "rule"]).any()
        for r in data.itertuples():
            if not r.feasible:
                continue
            rule = Rule(r.kind, r.rho, r.k_pi, r.k_x, decay=0 if pd.isna(r.decay) else r.decay)
            sol = solve(Beliefs(r.lam, r.lam_i, gain), rule)
            m = moments(sol)
            for k in ["loss", "rate_sd", "inflation_sd", "output_gap_sd"]:
                err = abs(m[k] - getattr(r, k))
                max_error = max(max_error, err)
                assert np.isclose(m[k], getattr(r, k), rtol=1e-7, atol=1e-7), (
                    gain,
                    r.lam,
                    r.lam_i,
                    k,
                    err,
                )
            checked += 1
        for _, g in data.groupby(["lam", "lam_i"]):
            if g.feasible.all():
                losses = g.set_index("rule").loss
                assert losses.fading <= losses.current + 1e-5
    targets = pd.read_csv(ROOT / "results/communication/history/primary_targets.csv")
    for feature in ["money_target", "inflation_target"]:
        w = targets.pivot(index="year", columns="model", values=feature)
        assert w.iloc[:, 0].eq(w.iloc[:, 1]).all()
    source = pd.read_csv(ROOT / "results/communication/interpretation/duration_breakevens.csv")
    first = source[(source.lam == 1) & (source.lam_i == 1) & (source.gain == 0.08)].iloc[0]
    assert abs(first.breakeven_decay - 0.61944793397) < 1e-7
    out = {
        "saved_feasible_policies_resolved": checked,
        "maximum_absolute_moment_difference": max_error,
        "nested_comparator_check": "passed",
        "historical_target_agreement": "45 reports, two features; passed",
        "duration_crossing": float(first.breakeven_decay),
    }
    path = ROOT / "results/communication/release"
    path.mkdir(exist_ok=True)
    (path / "numerical_audit.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
