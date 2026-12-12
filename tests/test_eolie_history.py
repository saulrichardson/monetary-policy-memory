"""Information-set and calendar checks for the historical extension."""

import numpy as np
import pandas as pd
import pytest

from eolie.history import predictions, scores
from eolie.model import solve


def sample_frame():
    """Create a bounded deterministic panel independent of external files."""
    quarter = pd.period_range("1980Q1", periods=140, freq="Q")
    t = np.arange(len(quarter))
    return pd.DataFrame(
        {"inflation": 3 + 0.4 * np.sin(t / 7), "rate": 4 + 0.5 * np.cos(t / 11)}, index=quarter
    )


def test_future_values_cannot_change_earlier_forecasts():
    frame = sample_frame()
    original = predictions(frame, solve(), window=24, first_target="1990Q1", last_target="2014Q4")
    changed = frame.copy()
    changed.loc["2010Q1":, "inflation"] += 100
    changed.loc["2010Q1":, "rate"] -= 25
    perturbed = predictions(
        changed, solve(), window=24, first_target="1990Q1", last_target="2014Q4"
    )
    fields = [
        "origin",
        "target",
        "variable",
        "horizon",
        "model",
        "persistence",
        "training_mean",
        "frozen_model",
    ]
    a = original.loc[original.origin < "2010Q1", fields].reset_index(drop=True)
    b = perturbed.loc[perturbed.origin < "2010Q1", fields].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)


def test_missing_inflation_preserves_horizon_and_persistence_age():
    frame = sample_frame()
    frame.loc["2009Q4":"2010Q1", "inflation"] = np.nan
    out = predictions(frame, solve(), window=24, first_target="2008Q1", last_target="2011Q4")
    for row in out.itertuples():
        assert pd.Period(row.target).ordinal - pd.Period(row.origin).ordinal == row.horizon
        assert row.window_end == row.origin
    old = out[(out.origin == "2010Q1") & (out.variable == "inflation")].iloc[0]
    assert old.persistence_age == 2
    assert old.persistence == frame.loc["2009Q3", "inflation"]
    assert not ((out.target.isin(["2009Q4", "2010Q1"])) & (out.variable == "inflation")).any()
    assert ((out.target == "2010Q1") & (out.variable == "rate")).any()


def test_absent_calendar_quarter_is_rejected():
    frame = sample_frame().drop(pd.Period("2001Q1"))
    with pytest.raises(ValueError, match="complete quarterly index"):
        predictions(frame, solve(), window=24)


def test_frozen_mean_comparison_uses_common_targets():
    """Earlier origins without a frozen fit must not enter its paired score."""
    out = predictions(
        sample_frame(), solve(), window=24, first_target="2008Q1", last_target="2010Q4"
    )
    scored = scores(out, draws=20)
    row = scored[(scored.variable == "rate") & (scored.horizon == 4)].iloc[0]
    paired = out[(out.variable == "rate") & (out.horizon == 4) & out.frozen_model.notna()]
    assert row.frozen_comparison_n == len(paired)
    assert row.frozen_comparison_n < row.n
    assert row.adaptive_rmse_on_frozen_targets == pytest.approx(
        np.sqrt(np.mean((paired.model - paired.observed) ** 2))
    )
