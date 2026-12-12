"""Information, timing, conditioning, and equation checks for floor forecasts."""

import numpy as np
import pytest

from eolie.floor import solve_episode
from eolie.floor_forecast import forecast_from_origin, solve_from_state
from eolie.model import Params, Policy, coefficients, solve
from eolie_validation import filtering


@pytest.mark.parametrize(
    "policy", [Policy(), Policy(kind="rolling", window=12), Policy(kind="geometric", decay=11 / 13)]
)
def test_arbitrary_inherited_history_recovers_unconstrained_graph(policy):
    solution = solve(policy=policy)
    initial = np.linspace(-0.0002, 0.0002, len(solution.T))
    path = solve_from_state(solution, initial, -np.inf, horizon=40)
    assert path.status == "converged"
    state = initial.copy()
    for t in range(40):
        np.testing.assert_allclose(path.outcomes[t], solution.H @ state, atol=1e-12)
        np.testing.assert_allclose(path.states[t], state, atol=1e-12)
        state = solution.T @ state


def test_default_surprise_experiment_is_unchanged_exactly():
    params, policy = Params(), Policy(kind="rolling", window=12)
    solution = solve(params, policy)
    shocks = np.array([0.0, -4 * params.sd_g, 0.0])
    old_api = solve_episode(params, policy, shocks, horizon=80)
    initial = np.zeros(len(solution.T))
    initial[:3] = shocks
    added_api = solve_episode(params, policy, shocks, horizon=80, initial_state=initial)
    np.testing.assert_array_equal(old_api.outcomes, added_api.outcomes)
    np.testing.assert_array_equal(old_api.states, added_api.states)
    assert old_api.diagnostics == added_api.diagnostics


@pytest.mark.parametrize("mean_rate", [2.0, 3.0])
@pytest.mark.parametrize("physical_floor", [0.0, 0.125])
def test_physical_floor_mapping_under_different_observation_offsets(mean_rate, physical_floor):
    solution = solve()
    state = np.zeros(len(solution.T))
    state[1] = -0.7
    internal_floor = (physical_floor - mean_rate) / 400
    path = solve_from_state(solution, state, internal_floor, horizon=100)
    assert path.status == "converged"
    assert path.binding.any()
    observed_rates = mean_rate + 400 * path.outcomes[:, 2]
    assert observed_rates.min() >= physical_floor - 1e-10
    np.testing.assert_allclose(observed_rates[path.binding], physical_floor, atol=1e-11)


def test_one_and_four_quarter_timing_uses_observed_origin_rate():
    solution = solve()
    posterior = np.array([0.001, -0.003, 0.002, 0.0003])
    mean = np.array([2.0, 4.0])
    observed_rate = float(mean[1] + 400 * solution.H[2] @ posterior)
    bundle = forecast_from_origin(solution, posterior, mean, observed_rate, horizon=40)
    assert bundle.status == "converged"
    assert not bundle.constrained.binding.any()
    for h in [1, 4]:
        expected = (
            mean + 400 * solution.H[[0, 2]] @ np.linalg.matrix_power(solution.T, h) @ posterior
        )
        np.testing.assert_allclose(bundle.linear[h - 1], expected, atol=1e-12)
        np.testing.assert_allclose(bundle.floor[h - 1], expected, atol=1e-12)
    assert bundle.initial_state[3] == pytest.approx((observed_rate - mean[1]) / 400)
    assert abs(bundle.diagnostics["inherited_rate_adjustment_annual_log_pp"]) < 1e-12
    np.testing.assert_array_equal(bundle.clipped, bundle.linear)


def test_actual_rate_override_is_shared_by_every_operator():
    solution = solve()
    posterior = np.array([0.001, -0.003, 0.002, 0.0003])
    mean = np.array([2.0, 4.0])
    bundle = forecast_from_origin(solution, posterior, mean, 3.5, horizon=40)
    initial = solution.T @ posterior
    initial[3] = (3.5 - mean[1]) / 400
    np.testing.assert_array_equal(bundle.initial_state, initial)
    np.testing.assert_allclose(bundle.constrained.states[0], initial, atol=1e-12)
    np.testing.assert_allclose(bundle.linear[0], mean + 400 * solution.H[[0, 2]] @ initial)


def test_binding_forecast_changes_private_outcomes_and_obeys_equations():
    solution = solve()
    posterior = np.array([0.0, -0.5, 0.0, 0.0])
    mean = np.array([2.0, 2.5])
    observed_rate = float(mean[1] + 400 * solution.H[2] @ posterior)
    assert observed_rate > 0
    bundle = forecast_from_origin(solution, posterior, mean, observed_rate, horizon=160)
    assert bundle.status == "converged"
    assert bundle.constrained.binding.any()
    np.testing.assert_array_equal(bundle.linear[:, 0], bundle.clipped[:, 0])
    assert np.max(np.abs(bundle.floor[:, 0] - bundle.linear[:, 0])) > 0.001
    assert bundle.floor[:, 1].min() >= -1e-10
    path = bundle.constrained
    c = coefficients(solution.params)
    pi, gap, rate = path.outcomes.T
    natural = c["natural_rate_z"] * path.states[:, 0] + c["natural_rate_g"] * path.states[:, 1]
    np.testing.assert_allclose(
        c["a"] * gap[:-1], c["a"] * gap[1:] - rate[:-1] + pi[1:] + natural[:-1], atol=1e-12
    )
    np.testing.assert_allclose(
        pi[:-1],
        solution.params.beta * pi[1:]
        + c["kappa"] * gap[:-1]
        + c["markup_loading"] * path.states[:-1, 2],
        atol=1e-12,
    )
    np.testing.assert_allclose(path.states[1:, 3], rate[:-1], atol=1e-12)
    longer = forecast_from_origin(solution, posterior, mean, observed_rate, horizon=320)
    assert longer.status == "converged"
    np.testing.assert_allclose(bundle.floor[:4], longer.floor[:4], atol=1e-11)


def test_origin_only_filter_and_offset_are_invariant_to_later_data():
    solution = solve()
    rng = np.random.default_rng(818)
    state = np.zeros(len(solution.T))
    values = []
    for _ in range(120):
        state = solution.T @ state + 0.03 * solution.B @ rng.normal(size=3)
        values.append(np.array([2.0, 4.0]) + 400 * solution.H[[0, 2]] @ state)
    values = np.array(values)
    changed = values.copy()
    changed[80:] += np.array([30.0, -20.0])

    def make_forecast(data):
        available = data[:80]
        mean = available.mean(axis=0)
        filtered, _ = filtering(solution, available, mean)
        return forecast_from_origin(
            solution, filtered[-1]["state"], mean, available[-1, 1], horizon=40
        )

    before, after = make_forecast(values), make_forecast(changed)
    np.testing.assert_array_equal(before.linear, after.linear)
    np.testing.assert_array_equal(before.floor, after.floor)
    np.testing.assert_array_equal(before.clipped, after.clipped)
    assert abs(before.diagnostics["origin_rate_match_error_annual_log_pp"]) < 1e-10


def test_failed_floor_solve_is_explicit_and_never_replaced_by_clipping():
    solution = solve()
    posterior = np.array([0.0, -0.5, 0.0, 0.0])
    mean = np.array([2.0, 2.5])
    observed_rate = float(mean[1] + 400 * solution.H[2] @ posterior)
    bundle = forecast_from_origin(
        solution, posterior, mean, observed_rate, max_iterations=1, horizon=40
    )
    assert bundle.status == "iteration_limit"
    assert np.isnan(bundle.floor).all()
    assert np.isfinite(bundle.linear).all()
    assert np.isfinite(bundle.clipped).all()


def test_inconsistent_initial_state_and_invalid_physical_mapping_are_rejected():
    solution = solve()
    with pytest.raises(ValueError, match="shocks must equal"):
        solve_episode(Params(), Policy(), np.zeros(3), initial_state=np.ones(4))
    with pytest.raises(ValueError, match="below the frozen rate mean"):
        forecast_from_origin(solution, np.zeros(4), np.array([2.0, 0.1]), 0.1, observed_floor=0.125)
