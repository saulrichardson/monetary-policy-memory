"""Caller-owned random streams preserve frozen experiments and compose safely."""

import numpy as np
import pytest

from communication_beliefs.interpretation import generate
from communication_beliefs.text_validation import _perm_diff


@pytest.mark.parametrize("split,seed", [("development", 1209), ("confirmation", 1210)])
def test_injected_stream_preserves_frozen_cases(split, seed):
    stream = np.random.default_rng(seed)
    assert generate(split, rng=stream) == generate(split)
    # A caller-owned stream must advance, not silently restart from the seed.
    assert generate(split, rng=stream) != generate(split)


def test_permutation_uses_supplied_stream_and_preserves_global_state():
    y = np.array([1., 2., 3., 8., 10., 12.])
    group = np.array([False, False, False, True, True, True])
    stream = np.random.default_rng(42)
    replay = np.random.default_rng(42)
    before = np.random.get_state()
    result = _perm_diff(y, group, n=127, rng=stream)
    assert result == _perm_diff(y, group, n=127, rng=replay)
    assert stream.bit_generator.state == replay.bit_generator.state
    assert stream.bit_generator.state != np.random.default_rng(42).bit_generator.state
    after = np.random.get_state()
    assert before[0] == after[0]
    np.testing.assert_array_equal(before[1], after[1])
    assert before[2:] == after[2:]
