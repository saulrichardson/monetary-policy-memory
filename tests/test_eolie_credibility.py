"""Independent tree reconstruction and policy-abandonment limiting cases."""

import numpy as np
import pytest
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import splu

from eolie.credibility import CredibilityEngine, expected_path, metrics
from eolie.shadow_floor import FloorEngine

CURRENT = {"kind": "current", "rho": 1., "k_pi": .571666567945423,
           "k_x": .10658775521651, "window": 1, "decay": 0.}
ROLLING = {"kind": "rolling", "rho": 1., "k_pi": 1.8724819013732483,
           "k_x": .15629088285659695, "window": 13, "decay": 0.}
FADING = {"kind": "geometric", "rho": 1., "k_pi": 2.682897473690809,
          "k_x": .16234121778690486, "window": 1, "decay": 12/13}


@pytest.mark.parametrize("policy", [CURRENT, ROLLING, FADING])
@pytest.mark.parametrize("inheritance", ["actual", "shadow"])
def test_zero_hazard_recovers_independent_floor_engine(policy, inheritance):
    a = CredibilityEngine(policy, CURRENT, inheritance=inheritance, hazard=0, horizon=80).solve()
    b = FloorEngine(policy, .95, inheritance, horizon=80).solve(8)
    assert a.status == b.status == "converged"
    np.testing.assert_allclose(a.outcomes, b.outcomes, atol=1e-12, rtol=0)
    assert metrics(a)["expected_loss"] == pytest.approx(metrics(a)["survival_loss"])


@pytest.mark.parametrize("hazard", [.01, .05, .2, 1.])
def test_switching_to_identical_rule_has_no_economic_effect(hazard):
    engine = CredibilityEngine(CURRENT, CURRENT, hazard=hazard, horizon=160)
    a = engine.solve()
    b = FloorEngine(CURRENT, .95, horizon=160).solve(8)
    assert a.status == b.status == "converged"
    np.testing.assert_allclose(a.outcomes, b.outcomes, atol=1e-12, rtol=0)
    for switch in range(1, 80):
        np.testing.assert_allclose(a.branches[switch-1, :80-switch], b.outcomes[switch:80],
                                   atol=1e-12, rtol=0)
    np.testing.assert_allclose(expected_path(a), b.outcomes[:80], atol=1e-12, rtol=0)


def test_shadow_abandonment_inherits_actual_rate_and_physical_states():
    engine = CredibilityEngine(FADING, CURRENT, inheritance="shadow", hazard=.05, horizon=80)
    a = engine.solve()
    assert a.status == "converged"
    assert np.any(a.notional_rate < a.floor-.001)
    np.testing.assert_allclose(a.branch_states[:, 0, 3], a.outcomes[:, 2], atol=1e-13)
    np.testing.assert_allclose(a.branch_states[:, 0, engine.b.natural_index],
                               .95*a.states[:, engine.s.natural_index], atol=1e-13)
    assert np.max(abs(a.branch_states[:, 0, 3]-a.notional_rate)) > .001
    # The first natural-rate innovation is present before the first switch.
    assert a.branch_states[0, 0, engine.b.natural_index] == pytest.approx(-8/400*.95)


def test_probabilistic_loss_is_not_loss_of_mean_path():
    a = CredibilityEngine(FADING, CURRENT, inheritance="shadow", hazard=.05, horizon=80).solve()
    assert a.status == "converged"
    got = metrics(a)
    h, expected_loss = a.hazard, 0.
    scales = np.array([400., 100., 400.])
    for t in range(80):
        expected_loss += (1-h)**t * ((a.outcomes[t]*scales)**2 @ [1, 1, .02])
        for switch in range(1, t+1):
            expected_loss += h*(1-h)**(switch-1) * (
                (a.branches[switch-1, t-switch]*scales)**2 @ [1, 1, .02])
    assert got["realization_probability_sum"] == pytest.approx(1)
    assert got["expected_loss"] == pytest.approx(expected_loss, abs=1e-10)
    loss_of_mean = np.sum((expected_path(a)*scales)**2 @ [1, 1, .02])
    assert got["expected_loss"] > loss_of_mean+.1


def test_unit_hazard_severe_episode_equals_common_fallback():
    baseline = FloorEngine(CURRENT, .95, horizon=80).solve(8)
    assert baseline.binding[0]
    for policy in [CURRENT, ROLLING, FADING]:
        for inheritance in ["actual", "shadow"]:
            a = CredibilityEngine(policy, CURRENT, inheritance=inheritance,
                                  hazard=1., horizon=80).solve()
            assert a.status == "converged" and a.binding[0]
            np.testing.assert_allclose(expected_path(a), baseline.outcomes,
                                       atol=1e-12, rtol=0)


def test_joint_scenario_tree_matches_eliminated_branches():
    """Solve the entire 52k-variable tree without affine elimination."""
    e = CredibilityEngine(FADING, CURRENT, inheritance="shadow", hazard=.05, horizon=80)
    got = e.solve()
    assert got.status == "converged"
    h, n, b, ns, bs, lam = e.horizon, e.s.nw, e.b.nw, e.s.ns, e.b.ns, e.hazard
    start = h*n
    size = start+h*h*b
    a, rhs = lil_matrix((size, size)), np.zeros(size)
    rhs[e.s.natural_index] = -8/400
    for t in range(h):
        j, bj = t*n, start+t*h*b
        a[j:j+ns, j:j+ns] = np.eye(ns)
        if t:
            a[j:j+ns, j-n:j] = -e.s.n[:ns]
        a[j+ns:j+n, j:j+n] = e.s.n[ns:]
        a[j+ns:j+n, bj+bs:bj+b] = -lam*e.mj
        if t+1 < h:
            a[j+ns:j+n, j+n:j+2*n] = -(1-lam)*e.s.m[ns:]
        else:
            a[j+ns:j+n, j:j+n] -= (1-lam)*e.mj @ e.f @ e.s.n[:ns]
        if got.binding[t]:
            a.rows[j+n-1], a.data[j+n-1] = [j+n-1], [1.]
            rhs[j+n-1] = e.floor
        for k in range(h):
            loc = bj+k*b
            a[loc:loc+bs, loc:loc+bs] = np.eye(bs)
            if k:
                a[loc:loc+bs, loc-b:loc] = -e.b.n[:bs]
            else:
                a[loc:loc+bs, j:j+n] = -e.reset
            a[loc+bs:loc+b, loc:loc+b] = e.b.n[bs:]
            if k+1 < h:
                a[loc+bs:loc+b, loc+b:loc+2*b] = -e.b.m[bs:]
            else:
                graph = np.vstack([np.eye(bs), e.b.f])
                a[loc+bs:loc+b, loc:loc+b] -= e.b.m[bs:] @ graph @ e.b.n[:bs]
            if got.branch_binding[t, k]:
                a.rows[loc+b-1], a.data[loc+b-1] = [loc+b-1], [1.]
                rhs[loc+b-1] = e.floor
    full = splu(a.tocsc()).solve(rhs)
    sy = full[:start].reshape(h, n)[:, [ns+1, ns, ns+2]]
    by = full[start:].reshape(h, h, b)[:, :, [bs+1, bs, bs+2]]
    np.testing.assert_allclose(sy, got.outcomes, atol=1e-12, rtol=0)
    np.testing.assert_allclose(by, got.branches, atol=1e-12, rtol=0)


def test_unconstrained_hazard_graph_solves_full_path():
    e = CredibilityEngine(ROLLING, CURRENT, inheritance="shadow", hazard=.1,
                          floor=-np.inf, horizon=80)
    a = e.solve()
    assert a.status == "converged"
    state = a.states[0].copy()
    for t in range(80):
        expected = (e.f @ state)[[1, 0, 2]]
        np.testing.assert_allclose(a.outcomes[t], expected, atol=1e-12, rtol=0)
        state = e.transition @ state


def test_longer_horizon_preserves_scored_paths():
    a = CredibilityEngine(FADING, CURRENT, inheritance="shadow", hazard=.2, horizon=80).solve()
    b = CredibilityEngine(FADING, CURRENT, inheritance="shadow", hazard=.2, horizon=160).solve()
    assert a.status == b.status == "converged"
    np.testing.assert_allclose(a.outcomes, b.outcomes[:80], atol=1e-12, rtol=0)
    np.testing.assert_allclose(a.branches[:80, :80], b.branches[:80, :80], atol=1e-12, rtol=0)
    assert max(v for k, v in a.diagnostics.items() if k.endswith("residual")) < 1e-10


def test_failed_equilibrium_not_scored():
    a = CredibilityEngine(FADING, CURRENT, hazard=.1, horizon=80).solve(max_iterations=1)
    assert a.status != "converged"
    with pytest.raises(ValueError, match="failed"):
        metrics(a)


def test_input_restrictions():
    with pytest.raises(ValueError, match="hazard"):
        CredibilityEngine(CURRENT, CURRENT, hazard=-.01)
    with pytest.raises(ValueError, match="current"):
        CredibilityEngine(CURRENT, ROLLING)
    with pytest.raises(ValueError, match="Finite"):
        CredibilityEngine(CURRENT, CURRENT).solve(np.nan)
