"""Tests for hazard-consistent doubt in the hybrid-beliefs economy."""

import pytest

from communication_beliefs.doubt import expectation_residual, solve_doubt
from communication_beliefs.experiments import selected_rules
from communication_beliefs.model import Beliefs
from eolie.model import moments

RULES = selected_rules()


@pytest.mark.parametrize("beliefs", [Beliefs(), Beliefs(0.6, 0.7)])
def test_doubt_is_irrelevant_when_announced_rule_is_the_fallback(beliefs: Beliefs) -> None:
    cur = RULES["current"]
    base = moments(solve_doubt(beliefs, cur, cur, 0.0))["loss"]
    for h in (0.05, 0.2, 0.5):
        assert moments(solve_doubt(beliefs, cur, cur, h))["loss"] == pytest.approx(base, rel=1e-12)


@pytest.mark.parametrize("name", ["fading", "rolling (13q)"])
def test_mixture_expectations_satisfy_private_equations(name: str) -> None:
    for b in (Beliefs(), Beliefs(0.6, 0.7)):
        assert expectation_residual(b, RULES[name], RULES["current"], 0.1) < 1e-12


def test_zero_hazard_matches_plain_solution() -> None:
    from communication_beliefs.model import solve

    b = Beliefs(0.8, 0.8)
    fad = RULES["fading"]
    assert moments(solve_doubt(b, fad, RULES["current"], 0.0))["loss"] == pytest.approx(
        moments(solve(b, fad))["loss"], rel=1e-12)


def test_doubt_erodes_memory_advantage() -> None:
    b = Beliefs()
    fad, cur = RULES["fading"], RULES["current"]
    losses = [moments(solve_doubt(b, fad, cur, h))["loss"] for h in (0.0, 0.05, 0.2)]
    assert losses[0] < losses[1] < losses[2]
