"""Independent recovery, memory, and terminal checks for shadow inheritance."""

import numpy as np
import pytest

from eolie.floor import solve_impact_episode
from eolie.model import Params
from eolie.shadow_floor import FloorEngine, metrics

POLICIES = [
    {"kind": "current", "rho": 1., "k_pi": .5716665656435583,
     "k_x": .1065877558344328, "window": 1, "decay": 0.},
    {"kind": "rolling", "rho": 1., "k_pi": 1.7339775565343887,
     "k_x": .15564740709797492, "window": 12, "decay": 0.},
    {"kind": "geometric", "rho": 1., "k_pi": 1.522999472490649,
     "k_x": .15428925140730923, "window": 12, "decay": 11/13},
]


@pytest.mark.parametrize("q", POLICIES)
def test_off_bound_conventions_are_identical(q):
    a = FloorEngine(q, .85, "actual").solve(4)
    b = FloorEngine(q, .85, "shadow").solve(4)
    assert a.status == b.status == "converged"
    assert not a.binding.any() and not b.binding.any()
    np.testing.assert_allclose(a.outcomes, b.outcomes, atol=1e-12, rtol=0)


@pytest.mark.parametrize("q", POLICIES)
def test_actual_recovers_separate_old_floor_solver(q):
    a = FloorEngine(q, .95, "actual", horizon=320).solve(8)
    b = solve_impact_episode(
        Params(), q["kind"], q["rho"], q["k_pi"], q["k_x"], np.zeros(3),
        window=q["window"], horizon=320,
        natural_rate_path=-8/400 * .95**np.arange(320),
    )
    assert a.status == b.status == "converged"
    np.testing.assert_allclose(a.outcomes[:80], b.outcomes[:80], atol=1e-10, rtol=0)


@pytest.mark.parametrize("q", POLICIES)
def test_shadow_preserves_unimplemented_feedback(q):
    a = FloorEngine(q, .95, "shadow").solve(8)
    assert a.status == "converged" and a.binding.any()
    pi, gap = a.outcomes[:, 0], a.outcomes[:, 1]
    if q["kind"] == "current":
        avg = pi
    elif q["kind"] == "rolling":
        avg = np.convolve(pi, np.ones(q["window"])/q["window"], mode="full")[:len(pi)]
    else:
        avg = np.zeros_like(pi)
        for t in range(len(pi)):
            avg[t] = (1-q["decay"])*pi[t] + (q["decay"]*avg[t-1] if t else 0)
    ledger = np.cumsum(q["k_pi"]*avg + q["k_x"]*gap)
    np.testing.assert_allclose(a.notional_rate, ledger, atol=1e-12, rtol=0)
    np.testing.assert_allclose(a.outcomes[:, 2], np.maximum(a.floor, ledger), atol=1e-12, rtol=0)
    assert np.min(ledger) < a.floor


def test_zero_inertia_removes_inheritance_distinction():
    q = {**POLICIES[0], "rho": 0., "k_pi": 1.5, "k_x": .5}
    a = FloorEngine(q, .95, "actual").solve(8)
    b = FloorEngine(q, .95, "shadow").solve(8)
    assert a.status == b.status == "converged"
    np.testing.assert_allclose(a.outcomes, b.outcomes, atol=1e-12, rtol=0)


def test_ar_state_tail_and_long_horizon_agree():
    a = FloorEngine(POLICIES[2], .97, "shadow", horizon=160).solve(9)
    b = FloorEngine(POLICIES[2], .97, "shadow", horizon=320).solve(9)
    assert a.status == b.status == "converged"
    np.testing.assert_allclose(a.outcomes[:80], b.outcomes[:80], atol=1e-11, rtol=0)
    assert max(v for k,v in a.diagnostics.items() if k.endswith("residual")) < 1e-11


def test_no_floor_agrees_even_for_severe_paths():
    a = FloorEngine(POLICIES[1], .97, "actual", floor=-np.inf).solve(9)
    b = FloorEngine(POLICIES[1], .97, "shadow", floor=-np.inf).solve(9)
    assert a.status == b.status == "converged"
    np.testing.assert_allclose(a.outcomes, b.outcomes, atol=1e-11, rtol=0)


def test_failure_cannot_receive_economic_score():
    path = FloorEngine(POLICIES[0], .95, "shadow").solve(8, max_iterations=1)
    assert path.status == "iteration_limit"
    with pytest.raises(ValueError, match="failed"):
        metrics(path)


def test_arbitrary_decay_and_interior_inertia():
    q = {**POLICIES[2], "rho": .8, "decay": .65}
    path = FloorEngine(q, .95, "shadow").solve(8)
    assert path.status == "converged"
    assert max(v for k,v in path.diagnostics.items() if k.endswith("residual")) < 1e-11


@pytest.mark.parametrize("inheritance", ["actual", "shadow"])
def test_accumulator_is_rescaled_geometric_filter(inheritance):
    q = POLICIES[2]
    a = FloorEngine(q, .95, inheritance).solve(8)
    accumulator = {**q, "kind": "accumulator", "k_pi": q["k_pi"]*(1-q["decay"])}
    b = FloorEngine(accumulator, .95, inheritance).solve(8)
    assert a.status == b.status == "converged"
    np.testing.assert_allclose(a.outcomes, b.outcomes, atol=1e-11, rtol=0)


def test_invalid_inputs_rejected():
    with pytest.raises(ValueError):
        FloorEngine(POLICIES[0], 1)
    with pytest.raises(ValueError):
        FloorEngine(POLICIES[0], .95, inheritance="unknown")
    with pytest.raises(ValueError):
        FloorEngine(POLICIES[0], .95).solve(float("nan"))
