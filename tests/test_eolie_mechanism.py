"""Independent checks of shock accounting and the increment-rule limit."""

import numpy as np
import pytest

from eolie.mechanism import (
    audit_floor_condensed,
    filter_checks,
    memory_ages,
    price_level_identity_error,
    shock_accounting,
    solve_impact_descriptor,
)
from eolie.model import Policy, impulse_responses, moments, solve


def test_shock_objectives_sum_to_full_policy_objective():
    solution = solve(policy=Policy(kind="rolling", window=12, phi_pi=10.0, phi_x=0.8))
    pieces = shock_accounting(solution, output_weight=0.25, rate_weight=0.04)
    assert sum(p["loss"] for p in pieces) == pytest.approx(
        moments(solution, 0.25, 0.04)["loss"], abs=1e-10
    )
    assert sum(p["loss_share"] for p in pieces) == pytest.approx(1.0)
    # Each contribution can also be calculated without a Lyapunov equation.
    irfs = impulse_responses(solution, 1600) * np.array([400.0, 100.0, 400.0])[None, :, None]
    energies = (irfs**2 * np.array([1.0, 0.25, 0.04])[None, :, None]).sum(axis=(0, 1))
    np.testing.assert_allclose(energies, [p["loss"] for p in pieces], atol=1e-10)


@pytest.mark.parametrize("kind", ["current", "rolling", "geometric"])
def test_independent_impact_equations_match_normalized_rule(kind):
    rho, k_pi, k_x = 0.94, 0.6, 0.05
    alternative = solve_impact_descriptor(kind, rho, k_pi, k_x)
    policy = Policy(
        rho=rho,
        phi_pi=k_pi / (1 - rho),
        phi_x=k_x / (1 - rho),
        kind=kind,
        window=12,
        decay=11 / 13 if kind == "geometric" else 0,
    )
    original = solve(policy=policy)
    np.testing.assert_allclose(
        impulse_responses(alternative), impulse_responses(original), atol=1e-11
    )


def test_increment_rule_has_consistent_continuous_limit():
    endpoint = solve_impact_descriptor("current", 1.0, 0.3, 0.05)
    near = solve_impact_descriptor("current", 0.999999, 0.3, 0.05)
    assert endpoint.residual < 1e-10
    assert endpoint.spectral_radius < 1
    np.testing.assert_allclose(impulse_responses(near), impulse_responses(endpoint), atol=1e-7)
    assert memory_ages(endpoint.policy)["total_inflation_age"] is None
    # Verify the increment policy row directly along every shock response.
    irfs = impulse_responses(endpoint, 100)
    lag_rate = np.vstack([np.zeros(3), irfs[:-1, 2]])
    np.testing.assert_allclose(
        irfs[:, 2] - lag_rate, 0.3 * irfs[:, 0] + 0.05 * irfs[:, 1], atol=1e-11
    )


def test_exact_exchange_does_not_follow_from_only_matching_mean_age():
    checks = filter_checks()
    assert checks["zero_output_feedback_swap_max_irf_error"] < 1e-11
    assert checks["matched_mean_age_error"] < 1e-12
    assert checks["positive_output_feedback_swap_max_irf_difference"] > 1e-6
    assert checks["matched_mean_age_max_irf_difference"] > 1e-6


@pytest.mark.parametrize("kind", ["current", "rolling", "geometric"])
def test_increment_rule_is_filtered_price_level_plus_cumulative_gap(kind):
    solution = solve_impact_descriptor(kind, 1.0, 1.5, 0.15)
    assert price_level_identity_error(solution, 1.5, 0.15) < 1e-10


def test_condensed_complementarity_matches_severe_floor_episode():
    audit = audit_floor_condensed(
        {"kind": "current", "rho": 1.0, "k_pi": 0.6, "k_x": 0.1}, horizon=80
    )
    assert audit["independent_success"]
    assert audit["main_status"] == "converged"
    assert audit["complementarity_residual"] < 1e-9
    assert audit["max_path_difference_displayed_units"] < 1e-6
    assert audit["independent_floor_quarters_first80"] > 0
