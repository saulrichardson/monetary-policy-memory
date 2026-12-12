"""Checks for the stronger tuning comparison and robust feasibility semantics."""

import numpy as np
import pytest

from eolie.model import Policy, moments, solve
from eolie.tuning import RATE_CAP, evaluate, policy_from_impacts, select_robust, tune


def test_impact_parameterization_preserves_source_rule():
    source = moments(solve(policy=Policy(rho=0.8, phi_pi=1.5, phi_x=0.5)))
    impact = evaluate("current", 0.8, 0.3, 0.1)
    for quantity in ["inflation_sd", "output_gap_sd", "rate_sd", "loss"]:
        assert impact[quantity] == pytest.approx(source[quantity], rel=1e-11)


def test_matched_total_age_has_different_output_feedback_memory():
    current = evaluate("current", 19 / 21, 0.5, 0.08)
    rolling = evaluate("rolling", 0.8, 2.0, 0.16)
    geometric = evaluate("geometric", 0.8, 1.7, 0.14)
    for row in [current, rolling, geometric]:
        assert row["total_inflation_filter_mean_age"] == pytest.approx(9.5)
    assert current["signal_mean_age"] == 0
    assert rolling["signal_mean_age"] == geometric["signal_mean_age"] == 5.5
    # Equal mean age is not equality of filters or equilibrium outcomes.
    assert current["inflation_sd"] != pytest.approx(rolling["inflation_sd"], rel=0.01)


@pytest.mark.parametrize(
    "kind,expected_loss",
    [("current", 14.8147803083), ("rolling", 10.3248805545), ("geometric", 10.5328913654)],
)
def test_impact_tuning_reproduces_fixed_rho_optima(kind, expected_loss):
    selected = tune(kind, fixed_rho=0.8)
    assert selected["loss"] == pytest.approx(expected_loss, abs=2e-7)
    assert selected["rate_sd"] <= RATE_CAP + 1e-7
    assert selected["equilibrium_residual"] < 1e-10
    assert not selected["impact_at_boundary"]


def test_freer_smoothing_improves_benchmark_and_reports_boundary():
    bounded = tune("current", rho_max=0.95)
    assert bounded["loss"] < 12
    assert bounded["rho"] == pytest.approx(0.95, abs=1e-6)
    assert bounded["rho_at_upper_bound"]
    assert bounded["rate_sd"] <= RATE_CAP + 1e-7


def test_increment_endpoint_requires_explicit_descriptor():
    with pytest.raises(ValueError, match="rho < 1"):
        policy_from_impacts("current", 1.0, 0.57, 0.11)


def test_robust_selection_excludes_infeasible_apparent_winner():
    losses = np.array([[1.0, 0.5], [1.2, 1.1], [1.1, 1.5]])
    rates = np.array([[2.0, 4.0], [2.0, 2.0], [2.0, 2.0]])
    choice = select_robust(losses, rates, cap=3.0, central_index=0)
    assert choice["central"] == 0
    assert choice["robust"] == 1
    np.testing.assert_allclose(choice["oracle"], [1.0, 1.1])
    assert not choice["all_feasible"][0]
    assert choice["excess"][0, 1] < 0  # Infeasible excess is not valid regret.
    assert choice["excess"][1].max() == pytest.approx(0.2)


def test_robust_selection_retains_missing_feasibility_as_failure():
    with pytest.raises(ValueError, match="feasible oracle"):
        select_robust(np.ones((2, 3)), np.full((2, 3), 4.0), cap=3.0)
