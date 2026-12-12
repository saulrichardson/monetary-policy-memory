"""Independent accounting and preference-domain checks for objective sensitivity."""

from dataclasses import replace

import numpy as np
import pytest

from eolie.memory_design import evaluate_design, solve_design
from eolie.model import impulse_responses, moments
from eolie.objective_sensitivity import (
    impulse_summary,
    reversal_threshold,
    tune_weighted,
    variance_components,
    weighted_score,
)


@pytest.mark.parametrize("weights", [(1, .02), (.048, .077), (4, 0)])
def test_objective_agrees_with_independent_covariance_measurement(weights):
    s = solve_design("geometric", .9, .6, .1, decay=.8)
    measurement = np.diag([400, 100, 400]) @ s.H
    variances = np.diag(measurement @ s.cov @ measurement.T)
    mm = moments(s, *weights)
    assert weighted_score(variances, *weights) == pytest.approx(mm["loss"], rel=1e-12)


@pytest.mark.parametrize("kind,window,decay", [("current", 1, 0), ("rolling", 13, 0), ("geometric", 1, 12/13)])
def test_signed_cumulative_effects_and_energies_agree_with_long_paths(kind, window, decay):
    s = solve_design(kind, 1, .6, .1, window=window, decay=decay)
    result = impulse_summary(s)
    path = impulse_responses(s, 2500)[:, :, 2] * [400, 100, 400]
    assert result["cumulative_signed_gap_pp_quarters"] == pytest.approx(path[:, 1].sum(), abs=1e-10)
    assert result["cumulative_negative_gap_pp_quarters"] == pytest.approx(-np.minimum(path[:, 1], 0).sum(), abs=1e-8)
    for j, key in enumerate(("markup_inflation_energy", "markup_output_energy", "markup_rate_energy")):
        assert result[key] == pytest.approx(np.square(path[:, j]).sum(), rel=1e-10)
    assert result["negative_area_tail_bound"] < 1e-8


def test_negative_area_does_not_credit_positive_recovery_overshoot():
    s = solve_design("rolling", 1, 1.8724819014, .1562908829, window=13)
    result = impulse_summary(s)
    assert result["cumulative_positive_gap_pp_quarters"] > .2
    assert result["cumulative_negative_gap_pp_quarters"] > -result["cumulative_signed_gap_pp_quarters"]
    flipped = impulse_summary(replace(s, B=-s.B))
    assert flipped["cumulative_negative_gap_pp_quarters"] == pytest.approx(result["cumulative_positive_gap_pp_quarters"], abs=1e-10)


def test_variance_dominance_has_no_nonnegative_weight_reversal():
    result = reversal_threshold(np.array([2, 3, 4]), np.array([3, 5, 4]), .02)
    assert result["positive_crossing"] is None
    assert result["preferred_below"] == "a"
    conditional = reversal_threshold(np.array([2, 5, 4]), np.array([3, 3, 4]), .02)
    assert conditional["positive_crossing"] == pytest.approx(.5)


def test_weighted_optimizer_recovers_central_current_policy():
    seed = evaluate_design("current", 1, .57166656795, .10658775522)
    row = tune_weighted("current", 1, .02, starts=[seed])
    assert row["loss"] == pytest.approx(11.2354969066, abs=2e-6)
    assert row["rho"] == pytest.approx(1, abs=1e-7)
    assert row["constraint_residual"] <= 2e-7
    assert row["loss"] == pytest.approx(weighted_score(variance_components(row), 1, .02))


def test_richer_families_retain_current_candidate_under_changed_weights():
    current = tune_weighted("current", .25, .1)
    rolling_one = tune_weighted("rolling", .25, .1, window=1, starts=[current])
    fading = tune_weighted("geometric", .25, .1, starts=[current])
    assert rolling_one["loss"] == pytest.approx(current["loss"], abs=1e-6)
    assert fading["loss"] <= current["loss"] + 1e-7
    assert fading["decay"] <= 12/13 + 1e-10


def test_negative_preference_weights_are_rejected():
    with pytest.raises(ValueError, match="nonnegative"):
        weighted_score(np.ones(3), -1, 0)
