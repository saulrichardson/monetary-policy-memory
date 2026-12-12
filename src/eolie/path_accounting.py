"""Exact expected-real-rate accounting for a solved linear equilibrium.

This decomposes a response inside one equilibrium. It is not an intervention
that changes today's rate while keeping future expectations fixed.
"""

from __future__ import annotations

import numpy as np

from .model import Solution, coefficients


def account(solution: Solution, shock: int = 2) -> dict[str, float]:
    """Decompose impact inflation and output using infinite expected paths.

    The IS equation implies x[0] = -sum(real-rate gaps)/a. Substituting
    this into the forward Phillips curve weights each future real-rate gap
    by 1 + beta + ... + beta**h. Stable matrix resolvents evaluate both
    sums exactly. Displayed inflation uses annualized log percentage points;
    accumulated price levels and output gaps use percent and percent-quarters.
    """
    if shock not in (0, 1, 2):
        raise ValueError("shock must index productivity, spending, or markup")
    p = solution.params
    c = coefficients(p)
    size = len(solution.T)
    unit = np.eye(size)
    cumulative = np.linalg.solve(unit - solution.T, unit)
    discounted = np.linalg.solve(unit - p.beta * solution.T, unit)
    initial = solution.B[:, shock]
    natural = np.zeros(size)
    natural[0] = c["natural_rate_z"]
    natural[1] = c["natural_rate_g"]
    real_gap = solution.H[2] - solution.H[0] @ solution.T - natural
    markup = np.zeros(size)
    markup[2] = c["markup_loading"]
    direct = float(markup @ discounted @ initial)
    current = float(-c["kappa"] / c["a"] * real_gap @ initial)
    all_rates = float(-c["kappa"] / c["a"] * real_gap @ cumulative @ discounted @ initial)
    future = all_rates - current
    inflation = float(solution.H[0] @ initial)
    gap = float(solution.H[1] @ initial)
    gap_from_rates = float(-real_gap @ cumulative @ initial / c["a"])
    return {
        "inflation_impact_pp": 400 * inflation,
        "direct_markup_pp": 400 * direct,
        "current_real_gap_contribution_pp": 400 * current,
        "future_real_gap_contribution_pp": 400 * future,
        "inflation_accounting_error_pp": 400 * abs(inflation - direct - current - future),
        "gap_impact_percent": 100 * gap,
        "gap_from_expected_real_gaps_percent": 100 * gap_from_rates,
        "gap_accounting_error_percent": 100 * abs(gap - gap_from_rates),
        "cumulative_gap_percent_quarters": float(100 * solution.H[1] @ cumulative @ initial),
        "terminal_price_level_percent": float(100 * solution.H[0] @ cumulative @ initial),
        "current_real_rate_gap_pp": float(400 * real_gap @ initial),
        "future_real_rate_gap_sum_pp": float(400 * real_gap @ (cumulative - unit) @ initial),
    }
