"""Independent filter recovery and chronological information-set protections."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from eolie import forecast_diagnosis as diagnosis
from eolie.model import Policy, solve
from eolie_validation import filtering


def synthetic_frame() -> pd.DataFrame:
    """A fixed calendar panel, deliberately not generated from the tested model."""
    dates = pd.period_range("1970Q1", "2012Q4", freq="Q")
    rng = np.random.default_rng(9871)
    values = np.zeros((len(dates), 2))
    for t in range(1, len(dates)):
        values[t] = 0.92 * values[t - 1] + rng.normal(size=2) * [0.4, 0.2]
    return pd.DataFrame(values + [3, 4], index=dates, columns=diagnosis.VARIABLES)


@pytest.mark.parametrize("missing", [False, True])
def test_linear_filter_map_matches_independent_existing_filter(missing):
    solution = solve(policy=Policy(rho=0.9, phi_pi=2, phi_x=0.25))
    values = synthetic_frame().iloc[:40].to_numpy(copy=True)
    if missing:
        values[5, 0] = np.nan
        values[16] = np.nan
        values[-1, 1] = np.nan
    mean = np.array([2.3, 3.9])
    expected, _ = filtering(solution, values, mean)
    weights = diagnosis.filter_weights(solution, np.isfinite(values))
    recovered = weights @ np.nan_to_num(values - mean, nan=0).ravel()
    np.testing.assert_allclose(recovered, expected[-1]["state"], rtol=2e-11, atol=1e-12)


def test_zero_noise_observation_equations_match_available_origin_values():
    solution = solve()
    values = synthetic_frame().iloc[:80].to_numpy()
    mean = np.array([2.1, 3.8])
    weights = diagnosis.filter_weights(solution, np.isfinite(values))
    state = weights @ (values - mean).ravel()
    np.testing.assert_allclose(mean + 400 * solution.H[[0, 2]] @ state, values[-1], atol=1e-11)


@pytest.mark.parametrize("center", ["fixed", "trailing_40", "trailing_80"])
@pytest.mark.parametrize("history", [1, 4, 20, 80, "expanding"])
def test_future_values_cannot_change_an_origin_projection(center, history):
    frame = synthetic_frame()
    original = frame.copy()
    origin = pd.Period("2000Q1")
    frame.loc[origin + 1 :, :] += 900
    spec = diagnosis.Specification(center=center, history=history)
    mean = np.array([3.0, 4.0])
    a, center_a = diagnosis.forecast_at(original, origin, spec, mean)
    b, center_b = diagnosis.forecast_at(frame, origin, spec, mean)
    np.testing.assert_array_equal(center_a, center_b)
    for horizon in (1, 4):
        np.testing.assert_array_equal(a[horizon], b[horizon])


def test_final_assessment_cannot_change_selected_specifications(monkeypatch):
    baseline = diagnosis.Specification()
    menus = {
        "policy": [baseline, replace(baseline, policy=Policy(rho=0.95))],
        "means": [baseline, replace(baseline, center="trailing_40")],
        "state": [baseline, replace(baseline, history=1)],
    }
    monkeypatch.setattr(diagnosis, "candidate_menus", lambda: menus)
    frame = synthetic_frame()
    altered = frame.copy()
    altered.loc["2008Q1":] *= 100
    choices_a, candidates_a = diagnosis.select_specifications(frame)
    choices_b, candidates_b = diagnosis.select_specifications(altered)
    assert choices_a == choices_b
    pd.testing.assert_frame_equal(candidates_a, candidates_b)
    assert set(candidates_a.rate_h4_n) == {45}


def test_calendar_and_horizon_timing_are_preserved():
    frame = synthetic_frame()
    frame.loc["2008Q2", "inflation"] = np.nan
    predictions = diagnosis.predict(
        frame, {"source": diagnosis.Specification()}, np.array([3, 4]), "2007Q4", "2008Q1", "2008Q4"
    )
    for row in predictions.itertuples():
        assert pd.Period(row.target) == pd.Period(row.origin) + row.horizon
    assert (
        predictions[(predictions.target == "2008Q2") & (predictions.variable == "inflation")]
        .observed.isna()
        .all()
    )
    assert predictions[predictions.horizon == 4].target.unique().tolist() == ["2008Q4"]
    with pytest.raises(ValueError, match="calendar"):
        diagnosis.forecast_at(
            frame.drop(pd.Period("2008Q2")),
            pd.Period("2008Q4"),
            diagnosis.Specification(),
            np.array([3, 4]),
        )
