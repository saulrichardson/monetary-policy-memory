"""Independent recovery and accounting checks for freely designed memory."""

import numpy as np
import pytest

from eolie.mechanism import solve_impact_descriptor
from eolie.memory_design import design_matrices, solve_design, tune_design
from eolie.model import Params, Policy, coefficients, impulse_responses, moments, solve
from eolie.tuning import RATE_CAP


@pytest.mark.parametrize("kind", ["current", "rolling", "geometric"])
def test_source_descriptor_recovery(kind):
    q = Policy(kind=kind, window=12, decay=.73)
    a = solve(Params(), q)
    b = solve_design(kind, q.rho, (1-q.rho)*q.phi_pi,
                     (1-q.rho)*q.phi_x, window=12, decay=.73)
    np.testing.assert_allclose(a.T, b.T, atol=2e-12)
    np.testing.assert_allclose(a.H, b.H, atol=2e-12)
    assert moments(a)["loss"] == pytest.approx(moments(b)["loss"], rel=1e-10)


@pytest.mark.parametrize("kind", ["current", "rolling", "geometric"])
def test_increment_endpoint_recovers_independent_implementation(kind):
    a = solve_impact_descriptor(kind, 1, .8, .1)
    b = solve_design(kind, 1, .8, .1)
    np.testing.assert_allclose(a.T, b.T, atol=2e-12)
    np.testing.assert_allclose(a.H, b.H, atol=2e-12)


@pytest.mark.parametrize("rho", [.6, 1])
def test_zero_memory_nests_current(rho):
    ref = impulse_responses(solve_design("current", rho, .8, .1), 100)
    rolling = impulse_responses(solve_design("rolling", rho, .8, .1, window=1), 100)
    geometric = impulse_responses(solve_design("geometric", rho, .8, .1, decay=0), 100)
    np.testing.assert_allclose(rolling, ref, atol=1e-12)
    np.testing.assert_allclose(geometric, ref, atol=1e-12)


def test_arbitrary_decay_private_and_policy_equations():
    p = Params()
    delta = .91
    rho, kpi, kx = .94, 1.3, .17
    s = solve_design("geometric", rho, kpi, kx, decay=delta)
    r = impulse_responses(s, 120)
    c = coefficients(p)
    state = s.B.copy()
    average = np.zeros(3)
    lagrate = np.zeros(3)
    for t in range(100):
        pi, x, rate = r[t]
        average = (1-delta)*pi + delta*average
        np.testing.assert_allclose(rate, rho*lagrate+kpi*average+kx*x, atol=2e-12)
        np.testing.assert_allclose(c["a"]*x, c["a"]*r[t+1,1]-rate+r[t+1,0]
                                   +c["natural_rate_z"]*state[0]
                                   +c["natural_rate_g"]*state[1], atol=2e-12)
        np.testing.assert_allclose(pi, p.beta*r[t+1,0]+c["kappa"]*x
                                   +c["markup_loading"]*state[2], atol=2e-12)
        lagrate = rate
        state = s.T @ state


def test_tuning_recovers_current_endpoint_and_cap():
    row = tune_design("current", thorough=False)
    assert row["rho"] == pytest.approx(1, abs=1e-6)
    assert row["loss"] == pytest.approx(11.235496906646, rel=1e-7)
    assert row["rate_sd"] <= RATE_CAP+2e-7
    assert row["converged_starts"] >= 2


def test_descriptor_refuses_fractional_window():
    with pytest.raises(ValueError):
        design_matrices("rolling", 1, .8, .1, window=2.5)


@pytest.mark.parametrize("delta", [0, .6, .923076923, .99])
def test_accumulator_parameterization_recovers_normalized_average(delta):
    chi = .19
    normalized = solve_design("geometric", 1, chi/(1-delta), .16, decay=delta)
    accumulator = solve_design("accumulator", 1, chi, .16, decay=delta)
    np.testing.assert_allclose(impulse_responses(normalized, 150),
                               impulse_responses(accumulator, 150), atol=2e-12)
    assert moments(normalized)["loss"] == pytest.approx(moments(accumulator)["loss"], rel=1e-10)


def test_exact_price_level_endpoint_keeps_finite_gain_and_stationarity():
    chi, kx = .19, .166
    s = solve_design("accumulator", 1, chi, kx, decay=1)
    r = impulse_responses(s, 500)
    price = np.cumsum(r[:, 0], axis=0)
    dr = r[:, 2]-np.vstack([np.zeros((1,3)), r[:-1,2]])
    np.testing.assert_allclose(dr, chi*price+kx*r[:,1], atol=2e-12)
    assert s.spectral_radius < 1
    np.testing.assert_allclose(price[-1], 0, atol=2e-11)
