"""Tests for the hybrid-beliefs Eo--Lie economy."""

import numpy as np
import pytest

from communication_beliefs.model import Beliefs, Rule, is_residual, solve
from eolie.memory_design import solve_design
from eolie.model import moments

RULES = [
    Rule("current", 0.8, 0.3, 0.1),
    Rule("rolling", 0.8, 0.3, 0.1, window=12),
    Rule("accumulator", 1.0, 0.188, 0.166, decay=0.991),
]


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r.kind)
def test_full_rationality_nests_baseline(rule: Rule) -> None:
    base = solve_design(
        rule.kind, rule.rho, rule.k_pi, rule.k_x, window=rule.window, decay=rule.decay
    )
    hyb = solve(Beliefs(), rule)
    ns0 = len(base.state_names)
    assert np.max(abs(hyb.F[:, :ns0] - base.F)) < 1e-12
    assert np.max(abs(hyb.F[:, ns0:])) < 1e-12
    assert moments(hyb)["loss"] == pytest.approx(moments(base)["loss"], rel=1e-10)


@pytest.mark.parametrize(
    "beliefs",
    [Beliefs(0.5, 1.0), Beliefs(0.5, 0.7), Beliefs(0.3, 0.5, 0.05, 0.9), Beliefs(0.0, 0.0)],
)
def test_quasi_differenced_is_matches_infinite_horizon(beliefs: Beliefs) -> None:
    assert is_residual(beliefs, RULES[0]) < 1e-12
    assert is_residual(beliefs, RULES[2]) < 1e-12


def test_solution_residual_and_stability() -> None:
    s = solve(Beliefs(0.5, 0.5), RULES[1])
    assert s.residual < 1e-10
    assert s.spectral_radius < 1


def test_belief_validation() -> None:
    with pytest.raises(ValueError):
        Beliefs(lam=1.2)
    with pytest.raises(ValueError):
        Beliefs(rho_b=1.0)


def test_e1_full_information_point_recovers_baseline_ranking() -> None:
    from communication_beliefs.experiments import frozen_grid

    df = frozen_grid(np.array([1.0]), np.array([1.0]), (0.08,)).set_index("rule")
    assert df.loc["current", "loss"] == pytest.approx(11.2355, abs=1e-3)
    assert df.loc["fading", "gain_vs_current_pct"] == pytest.approx(-16.86, abs=0.05)
    assert df.loc["rolling (13q)", "gain_vs_current_pct"] == pytest.approx(-13.78, abs=0.05)


def test_documented_pricing_and_learning_laws_hold_at_arbitrary_states() -> None:
    """Check the stated BGR two-period PC and learner timing independently."""
    from eolie.model import Params, coefficients

    p = Params()
    c = coefficients(p)
    rng = np.random.default_rng(20261210)
    for b in [Beliefs(0.2, 0.7), Beliefs(0.3, 0.5, 0.05, 0.9), Beliefs(0, 0), Beliefs(1, 1)]:
        s = solve(b, RULES[0])
        for _ in range(4):
            state = rng.normal(scale=0.01, size=len(s.state_names))
            pi, gap, rate = s.H @ state
            next_state = s.T @ state
            expected_pi = s.H[0] @ next_state
            wp = s.state_names.index("learner_inflation")
            rhs = c["kappa"] * gap + c["markup_loading"] * state[2]
            rhs += p.beta * (b.lam * expected_pi + (1 - b.lam) * b.rho_b * state[wp])
            assert pi == pytest.approx(rhs, abs=1e-12)
            for name, observed in [
                ("learner_inflation", pi),
                ("learner_output_gap", gap),
                ("learner_rate", rate),
            ]:
                k = s.state_names.index(name)
                expected = b.rho_b * ((1 - b.gain) * state[k] + b.gain * observed)
                assert next_state[k] == pytest.approx(expected, abs=1e-12)
