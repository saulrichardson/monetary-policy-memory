"""Mathematical checks independent of saved research outputs."""

from dataclasses import replace

import numpy as np
import pytest

from eolie.model import (
    Params,
    Policy,
    coefficients,
    covariance_by_shock,
    impulse_responses,
    moments,
    solve,
)


@pytest.mark.parametrize(
    "kind,window,decay", [("current", 1, 0.0), ("rolling", 12, 0.0), ("geometric", 12, 11 / 13)]
)
def test_equilibrium_and_covariance(kind, window, decay):
    s = solve(policy=Policy(kind=kind, window=window, decay=decay))
    assert s.residual < 1e-10
    assert s.spectral_radius < 1
    ir = impulse_responses(s, 800)
    np.testing.assert_allclose(
        np.einsum("tij,tkj->ik", ir, ir), s.H @ s.cov @ s.H.T, atol=1e-12, rtol=1e-8
    )
    np.testing.assert_allclose(
        covariance_by_shock(s).sum(axis=0), s.H @ s.cov @ s.H.T, atol=1e-12, rtol=1e-8
    )


def test_zero_added_memory_is_identical():
    a = solve()
    b = solve(policy=Policy(kind="rolling", window=1))
    c = solve(policy=Policy(kind="geometric", decay=0.0))
    for s in [b, c]:
        np.testing.assert_allclose(
            impulse_responses(a), impulse_responses(s), atol=1e-12, rtol=1e-9
        )


def test_swap_smoothing_and_geometric_memory_in_inflation_only_rule():
    a = solve(policy=Policy(rho=0.8, phi_x=0.0, kind="geometric", decay=0.6))
    b = solve(policy=Policy(rho=0.6, phi_x=0.0, kind="geometric", decay=0.8))
    np.testing.assert_allclose(impulse_responses(a), impulse_responses(b), atol=1e-11, rtol=1e-8)
    # Output feedback uses the rate-smoothing filter, so exchanging filters is
    # no longer an equivalence once that separate channel is active.
    c = solve(policy=replace(a.policy, phi_x=0.5))
    d = solve(policy=replace(b.policy, phi_x=0.5))
    assert np.max(abs(impulse_responses(c) - impulse_responses(d))) > 1e-5


def test_markup_recursion_and_resource_identity():
    p = Params()
    c = coefficients(p)
    assert c["natural_z"] + c["natural_g"] == pytest.approx(1.0)
    assert c["markup_loading"] == pytest.approx(
        (1 - p.calvo) * (1 - p.calvo * p.beta * p.rho_m) / p.calvo * p.markup / (1 + p.markup)
    )
    assert c["markup_loading"] > c["calvo_factor"] * p.markup / (1 + p.markup)


def test_first_order_benchmark_is_close_but_not_exact():
    m = moments(solve())
    values = np.array([m["inflation_sd"], m["output_gap_sd"], m["rate_sd"]])
    published = np.array([3.24, 2.37, 3.15])
    assert np.max(abs(values / published - 1)) < 0.01
    assert np.max(abs(values - published)) > 0.005


def test_indeterminate_rule_rejected():
    with pytest.raises(ValueError):
        solve(policy=Policy(phi_pi=0.2, phi_x=0.0))


def test_matching_geometric_mean_age():
    n = 12
    delta = (n - 1) / (n + 1)
    j = np.arange(1000)
    weights = (1 - delta) * delta**j
    assert weights.sum() == pytest.approx(1)
    assert weights @ j == pytest.approx((n - 1) / 2)
