"""Independent equation and terminal-condition checks for rate-floor paths."""

import numpy as np
import pytest

from eolie.floor import episode_metrics, solve_episode, solve_impact_episode
from eolie.model import Params, Policy, coefficients, solve


@pytest.mark.parametrize(
    "policy",
    [
        Policy(),
        Policy(kind="rolling", window=12),
        Policy(kind="geometric", decay=11 / 13),
        Policy(rho=0.98),
    ],
)
def test_inactive_floor_recovers_linear_equilibrium(policy):
    params = Params()
    initial = np.array([0.001, -0.001, 0.001])
    result = solve_episode(params, policy, initial, horizon=40)
    linear = solve(params, policy)
    state = np.zeros(len(linear.state_names))
    state[:3] = initial
    expected = []
    for _ in range(40):
        expected.append(linear.H @ state)
        state = linear.T @ state
    assert result.status == "converged"
    assert not result.binding.any()
    np.testing.assert_allclose(result.outcomes, expected, atol=1e-11, rtol=1e-9)


def test_binding_equations_actual_rate_inertia_and_terminal_convergence():
    params, policy = Params(), Policy()
    initial = np.array([0.0, -4 * params.sd_g, 0.0])
    result = solve_episode(params, policy, initial, horizon=100)
    assert result.status == "converged"
    assert result.binding.any()
    expected_floor = -np.log(1.04) / 4
    assert result.floor == pytest.approx(expected_floor)
    np.testing.assert_allclose(result.states[1:, 3], result.outcomes[:-1, 2], atol=1e-12)
    np.testing.assert_allclose(
        result.outcomes[:, 2], np.maximum(result.floor, result.notional_rate), atol=1e-10
    )
    # Check private equations directly, without the stacked-system matrices.
    c = coefficients(params)
    pi, x, rate = result.outcomes.T
    natural = c["natural_rate_z"] * result.states[:, 0]
    natural += c["natural_rate_g"] * result.states[:, 1]
    np.testing.assert_allclose(
        c["a"] * x[:-1],
        c["a"] * x[1:] - rate[:-1] + pi[1:] + natural[:-1],
        atol=1e-10,
    )
    np.testing.assert_allclose(
        pi[:-1],
        params.beta * pi[1:] + c["kappa"] * x[:-1] + c["markup_loading"] * result.states[:-1, 2],
        atol=1e-10,
    )
    longer = solve_episode(params, policy, initial, horizon=200)
    assert longer.status == "converged"
    np.testing.assert_allclose(result.outcomes, longer.outcomes[:100], atol=1e-10)
    assert episode_metrics(result)["floor_quarters"] > 0


def test_invalid_inputs_and_unverified_paths_are_not_scored():
    with pytest.raises(ValueError):
        solve_episode(Params(), Policy(), np.zeros(2))
    with pytest.raises(ValueError):
        solve_episode(Params(), Policy(), np.zeros(3), floor=0.001)
    result = solve_episode(Params(), Policy(), np.array([0.0, -1.0, 0.0]), max_iterations=1)
    assert result.status != "converged"
    with pytest.raises(ValueError):
        episode_metrics(result)


def test_direct_forcing_matches_equivalent_source_natural_rate_path():
    params, policy = Params(), Policy(kind="rolling", window=12)
    shock = -4 * params.sd_g
    source = solve_episode(params, policy, np.array([0.0, shock, 0.0]), horizon=120)
    forcing = coefficients(params)["natural_rate_g"] * shock * params.rho_g ** np.arange(120)
    direct = solve_episode(params, policy, np.zeros(3), horizon=120, natural_rate_path=forcing)
    assert source.status == direct.status == "converged"
    assert direct.binding.any()
    np.testing.assert_allclose(source.outcomes, direct.outcomes, atol=1e-11)


@pytest.mark.parametrize("kind", ["current", "rolling", "geometric"])
def test_exact_increment_rule_and_persistent_forcing_converge(kind):
    params = Params()
    gains = {"current": (0.572, 0.107), "rolling": (1.734, 0.156), "geometric": (1.523, 0.154)}
    k_pi, k_x = gains[kind]
    short = solve_impact_episode(
        params,
        kind,
        1.0,
        k_pi,
        k_x,
        np.zeros(3),
        horizon=320,
        natural_rate_path=-0.02 * 0.95 ** np.arange(320),
    )
    long = solve_impact_episode(
        params,
        kind,
        1.0,
        k_pi,
        k_x,
        np.zeros(3),
        horizon=640,
        natural_rate_path=-0.02 * 0.95 ** np.arange(640),
    )
    assert short.status == long.status == "converged"
    np.testing.assert_allclose(short.outcomes[:80], long.outcomes[:80], atol=1e-11)
    assert short.binding.any()
    pi, gap, rate = short.outcomes.T
    if kind == "current":
        average = pi
    elif kind == "rolling":
        average = np.convolve(pi, np.ones(12) / 12)[: len(pi)]
    else:
        average = np.zeros(len(pi))
        for t in range(len(pi)):
            average[t] = 2 / 13 * pi[t] + (11 / 13 * average[t - 1] if t else 0)
    notional = np.r_[0.0, rate[:-1]] + k_pi * average + k_x * gap
    np.testing.assert_allclose(rate, np.maximum(short.floor, notional), atol=1e-11)
    free = solve_impact_episode(
        params,
        kind,
        1.0,
        k_pi,
        k_x,
        np.zeros(3),
        horizon=320,
        floor=-np.inf,
        natural_rate_path=-0.02 * 0.95 ** np.arange(320),
    )
    # An anticipated constraint changes private behavior, not just the rate.
    assert np.max(np.abs(short.outcomes[:, :2] - free.outcomes[:, :2])) > 0.001


def test_short_horizon_detects_rebinding_in_linear_terminal_continuation():
    params = Params()
    short = solve_episode(params, Policy(), np.array([0.0, -6 * params.sd_g, 0.0]), horizon=2)
    assert short.status == "terminal_rebind"
    assert short.diagnostics["tail_minimum_rate_deviation"] < short.floor
    with pytest.raises(ValueError):
        episode_metrics(short, quarters=2)
