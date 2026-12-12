from decimal import Decimal

import numpy as np
import pytest

from communication_beliefs.communication_exposure import exposure
from communication_beliefs.interpretation import generate, gold
from communication_beliefs.interpretation_extensions import conditions


@pytest.mark.parametrize("split", ["development", "confirmation"])
def test_gold_against_decimal_arithmetic(split):
    for rec in generate(split):
        if rec["variant"] not in ["plain", "technical", "worked_example"]:
            continue
        p = {k: Decimal(str(v)) for k, v in rec["parameters"].items()}
        for q, expected in zip(rec["questions"], rec["gold"], strict=True):
            rates = []
            for name in ["A", "B"]:
                s = {k: Decimal(str(v)) for k, v in q[name].items()}
                memory = p["delta"] * s["previous_memory"] + s["inflation_gap"]
                rates.append(
                    p["rho"] * s["previous_rate"] + p["k"] * memory + p["b"] * s["output_gap"]
                )
            assert expected == (
                "equal"
                if rates[0] == rates[1]
                else "A_higher"
                if rates[0] > rates[1]
                else "B_higher"
            )


def test_missing_duration_covers_dense_parameter_grid():
    for rec in generate("confirmation"):
        if rec["variant"] != "missing_duration":
            continue
        p = rec["parameters"]
        for q, expected in zip(rec["questions"], rec["gold"], strict=True):
            possible = {gold(q, p["rho"], p["k"], p["b"], d) for d in np.linspace(0, 1, 201)}
            assert expected == (next(iter(possible)) if len(possible) == 1 else "undetermined")


def test_splits_have_disjoint_parameters():
    def vals(split):
        return {tuple(r["parameters"].values()) for r in generate(split)}

    assert not vals("development") & vals("confirmation")


@pytest.mark.parametrize("rho", [0, 0.5, 0.95, 1])
@pytest.mark.parametrize("delta", [0, 0.5, 0.99, 1])
def test_discounted_exposure_independent_double_sum(rho, delta):
    beta = 0.99
    h = 37
    reference = sum(
        beta**t * sum(rho ** (t - j) * delta**j for j in range(1, t + 1)) for t in range(1, h + 1)
    )
    assert exposure(beta, rho, delta, h) == pytest.approx(reference, rel=1e-12, abs=1e-12)
    assert exposure(beta, rho, delta, 10000) == pytest.approx(
        exposure(beta, rho, delta), rel=1e-10, abs=1e-10
    )


def test_exposure_monotone_and_limits():
    assert exposure(0.99, 1, 0) == 0
    assert exposure(0.99, 0, 0.5) == pytest.approx(0.495 / (1 - 0.495))
    for r in [0, 0.5, 0.9, 1]:
        assert np.all(np.diff([exposure(0.99, r, d) for d in np.linspace(0, 1, 50)]) > 0)


def test_conditions_distinguish_necessary_from_sufficient():
    rows = conditions("development")
    a = next(r for r in rows if r["variant"] == "conditional_iff")
    b = next(r for r in rows if r["variant"] == "conditional_floor")
    assert a["gold"][0] == "B_higher"
    assert b["gold"][0] == "undetermined"
    assert a["gold"][2] == b["gold"][2] == "equal"
