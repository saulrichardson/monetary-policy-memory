"""Policy history identities are separate from equilibrium propagation."""

import numpy as np
import pytest

from eolie.contribution import inflation_history_weights


@pytest.mark.parametrize("kind", ["current", "rolling", "geometric"])
def test_history_kernel_recovers_rate_recursion(kind):
    rng = np.random.default_rng(218)
    inflation = rng.normal(size=60)
    gaps = rng.normal(size=60)
    gain, gap_gain, n, delta = .7, .2, 13, 12/13
    signals = []
    for t, value in enumerate(inflation):
        if kind == "current":
            signals.append(value)
        elif kind == "rolling":
            signals.append(inflation[max(0, t-n+1):t+1].sum()/n)
        else:
            signals.append((1-delta)*value + delta*(signals[t-1] if t else 0))
    recursive = np.cumsum(gain*np.array(signals)+gap_gain*gaps)
    weights = inflation_history_weights(kind, gain, len(inflation), window=n, decay=delta)
    direct = np.convolve(inflation, weights)[:len(inflation)]+gap_gain*np.cumsum(gaps)
    np.testing.assert_allclose(direct, recursive, atol=1e-13)


def test_filters_nest_current_rule_without_added_memory():
    reference = inflation_history_weights("current", .6, 50)
    np.testing.assert_array_equal(reference, inflation_history_weights("rolling", .6, 50))
    np.testing.assert_array_equal(reference, inflation_history_weights("geometric", .6, 50))
