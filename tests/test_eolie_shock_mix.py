"""Independent estimation and information-set checks for the shock mix."""

import numpy as np
from numpy.testing import assert_allclose

from eolie.model import solve
from eolie.shock_mix import MixLikelihood, params_from_logs, simulate
from eolie_validation import filtering


def test_reweighted_covariance_matches_fresh_equilibrium():
    original = solve()
    logs = np.log([0.6, 1.3, 0.8])
    problem = MixLikelihood(original, np.zeros((3, 2)), np.zeros(2))
    stationary, process = problem.covariance(logs)
    fresh = solve(params_from_logs(logs))
    assert_allclose(stationary, fresh.cov, rtol=2e-10, atol=1e-14)
    assert_allclose(process, fresh.B @ fresh.B.T, rtol=2e-10, atol=1e-14)


def test_likelihood_and_states_agree_with_independent_existing_filter():
    original = solve()
    mean = np.array([2.0, 4.0])
    logs = np.log([0.7, 1.2, 0.8])
    fresh = solve(params_from_logs(logs))
    values = simulate(fresh, mean, 55, np.random.default_rng(53))
    values[5, 0] = np.nan
    values[10] = np.nan
    problem = MixLikelihood(original, values, mean)
    nll, states = problem.filter(logs, True)
    reference, _ = filtering(fresh, values, mean)
    assert_allclose(nll, -sum(p["log_score"] for p in reference), rtol=1e-10, atol=1e-9)
    assert_allclose(states, [p["state"] for p in reference], rtol=1e-9, atol=1e-12)


def test_future_observations_do_not_change_past_filtered_states():
    solution = solve()
    mean = np.array([2.0, 4.0])
    values = simulate(solution, mean, 40, np.random.default_rng(144))
    changed = values.copy()
    changed[21:] += 100
    _, first = MixLikelihood(solution, values, mean).filter(np.zeros(3), True)
    _, second = MixLikelihood(solution, changed, mean).filter(np.zeros(3), True)
    assert_allclose(first[:21], second[:21], rtol=0, atol=0)


def test_common_scale_changes_uncertainty_but_not_state_inference():
    solution = solve()
    values = simulate(solution, np.zeros(2), 30, np.random.default_rng(119))
    problem = MixLikelihood(solution, values, np.zeros(2))
    _, first = problem.filter(np.zeros(3), True)
    _, second = problem.filter(np.repeat(np.log(0.32), 3), True)
    assert_allclose(first, second, rtol=1e-9, atol=1e-12)


def test_three_scale_fit_contains_common_scale_comparator():
    solution = solve()
    mean = np.array([2.0, 4.0])
    values = simulate(
        solve(params_from_logs(np.log([1.2, 0.6, 0.9]))), mean, 100, np.random.default_rng(111)
    )
    result = MixLikelihood(solution, values, values.mean(0)).fit([np.zeros(3)])
    assert result["success"]
    assert result["nll"] <= result["common_nll"] + 1e-7
    assert result["likelihood_ratio_vs_common"] >= -1e-7
