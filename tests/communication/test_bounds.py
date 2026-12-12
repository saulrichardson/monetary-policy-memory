"""E6 / Stage D checks: nesting of fading memory and the region readout."""

from __future__ import annotations

import pandas as pd
import pytest

from communication_beliefs.bounds import REGIONS, region_readout
from communication_beliefs.experiments import evaluate, selected_rules, tune
from communication_beliefs.model import Beliefs, Rule


def test_fading_with_zero_decay_is_the_current_rule() -> None:
    b = Beliefs(0.6, 0.5, 0.08, 0.95)
    cur = Rule("current", 0.7, 0.4, 0.1, 13, 11 / 13)
    fad = Rule("accumulator", 0.7, 0.4, 0.1, 13, 0.0)
    a, c = evaluate(b, cur), evaluate(b, fad)
    assert a is not None and c is not None
    assert c["loss"] == pytest.approx(a["loss"], rel=1e-10)


def test_seeded_fading_never_ends_above_current() -> None:
    # (0.7, 0.5) at gain 0.08: the unseeded first E6 run left fading 3.6% above current.
    b = Beliefs(0.7, 0.5, 0.08, 0.95)
    rules = selected_rules()
    cur = tune(b, "current", rules["current"])
    seed = [[cur["rho"], cur["k_pi"], cur["k_x"], 0.0]]
    fad = tune(b, "accumulator", rules["fading"], extra_seeds=seed)
    assert float(fad["loss"]) <= float(cur["loss"]) + 1e-9


def test_region_readout_counts_grid_points() -> None:
    grid = [round(0.1 * i, 2) for i in range(11)]
    surf = pd.DataFrame([{"lam": a, "lam_i": b, "fading_vs_current_pct": -1.0,
                          "current_loss": 10.0, "fading_loss": 9.9}
                         for a in grid for b in grid])
    out = region_readout(surf).set_index("region")
    assert out.loc["households (surveys, lab without projections)", "points"] == 16
    assert out.loc["baseline rational-expectations benchmark", "points"] == 1
    assert set(out.index) == set(REGIONS)


def test_fast_learning_household_infeasibility_is_the_cap() -> None:
    """At (0, 0), g = .25 stable rules exist but none meets the baseline cap."""
    from communication_beliefs.bounds import _min_rate_sd
    from eolie.tuning import RATE_CAP

    b = Beliefs(0.0, 0.0, 0.25, 0.95)
    ratio = _min_rate_sd(b, "current") / RATE_CAP
    assert 1.0 < ratio < 1.5
    r = tune(b, "current", selected_rules()["current"], cap=1.5 * RATE_CAP)
    assert float(r["rate_sd"]) <= 1.5 * RATE_CAP + 1e-6
