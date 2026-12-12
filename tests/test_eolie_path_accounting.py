"""Expected-path identities independently tie policy timing to observables."""

import numpy as np
import pytest

from eolie.model import Params, Policy, coefficients, solve
from eolie.path_accounting import account


@pytest.mark.parametrize("kind", ["current", "rolling", "geometric"])
def test_forward_accounting_recovers_all_shock_responses(kind):
    solution = solve(Params(), Policy(kind=kind, window=12, decay=11 / 13))
    for shock in range(3):
        result = account(solution, shock)
        assert result["inflation_accounting_error_pp"] < 1e-10
        assert result["gap_accounting_error_percent"] < 1e-10


def test_expected_rate_weighting_matches_direct_long_path_sum():
    solution = solve()
    c = coefficients(solution.params)
    state = solution.B[:, 2].copy()
    total = 0.0
    weight = 0.0
    for t in range(2000):
        outcomes = solution.H @ state
        next_state = solution.T @ state
        real_gap = outcomes[2] - solution.H[0] @ next_state
        real_gap -= c["natural_rate_z"] * state[0] + c["natural_rate_g"] * state[1]
        weight += solution.params.beta**t
        total -= c["kappa"] / c["a"] * weight * real_gap * 400
        state = next_state
    result = account(solution)
    assert np.isclose(
        total,
        result["current_real_gap_contribution_pp"] + result["future_real_gap_contribution_pp"],
        atol=1e-11,
    )
