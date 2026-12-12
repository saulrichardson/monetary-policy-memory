"""Information-set, endpoint, missingness, and paired-score protocol checks."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from eolie.floor_validation import predictions, scores
from eolie.model import solve


def sample_frame():
    """Return synthetic observations spanning the complete frozen fit window."""
    dates = pd.period_range("1984Q1", periods=132, freq="Q")
    t = np.arange(len(dates))
    return pd.DataFrame(
        {"inflation": 3 + 0.3 * np.sin(t / 8), "rate": 4 + 0.4 * np.cos(t / 10)}, index=dates
    )


def linear_operator_stub(solution, posterior, mean, observed_rate, *, observed_floor, horizon):
    """Exercise wrapper timing without duplicating the separately tested solver."""
    state = solution.T @ posterior
    state[3] = (observed_rate - mean[1]) / 400
    initial = state.copy()
    linear = []
    for _ in range(horizon):
        linear.append(mean + 400 * solution.H[[0, 2]] @ state)
        state = solution.T @ state
    linear = np.array(linear)
    clipped = linear.copy()
    clipped[:, 1] = np.maximum(observed_floor, clipped[:, 1])
    return SimpleNamespace(
        linear=linear,
        floor=clipped.copy(),
        clipped=clipped,
        initial_state=initial,
        status="converged",
        diagnostics={},
        constrained=SimpleNamespace(binding=linear[:, 1] < observed_floor, diagnostics={}),
    )


def test_future_observations_do_not_change_earlier_origin_projections():
    frame = sample_frame()
    windows = (("test", "2008Q4", "2014Q4", True),)
    for mode in ("frozen", "rolling"):
        original, _ = predictions(
            frame,
            solve(),
            mean_mode=mode,
            window=24,
            horizon=8,
            check_horizon=16,
            windows=windows,
            forecaster=linear_operator_stub,
        )
        perturbed = frame.copy()
        perturbed.loc["2011Q1":, "inflation"] += 20
        perturbed.loc["2011Q1":, "rate"] -= 10
        changed, _ = predictions(
            perturbed,
            solve(),
            mean_mode=mode,
            window=24,
            horizon=8,
            check_horizon=16,
            windows=windows,
            forecaster=linear_operator_stub,
        )
        fields = [
            "origin",
            "target",
            "variable",
            "horizon",
            "linear",
            "clipped",
            "floor",
            "persistence",
            "mean_forecast",
            "inflation_offset",
            "rate_offset",
        ]
        a = original.loc[original.origin < "2011Q1", fields].reset_index(drop=True)
        b = changed.loc[changed.origin < "2011Q1", fields].reset_index(drop=True)
        pd.testing.assert_frame_equal(a, b)


def test_missing_targets_remain_on_calendar_and_persistence_uses_latest_observation():
    frame = sample_frame()
    frame.loc["2010Q4":"2011Q1", "inflation"] = np.nan
    out, _ = predictions(
        frame,
        solve(),
        window=24,
        horizon=8,
        check_horizon=16,
        windows=(("test", "2009Q1", "2012Q4", True),),
        forecaster=linear_operator_stub,
    )
    for row in out.itertuples():
        assert pd.Period(row.target).ordinal - pd.Period(row.origin).ordinal == row.horizon
        assert row.window_end == row.origin
    missing = out[(out.target == "2010Q4") & (out.variable == "inflation")]
    assert len(missing) == 2
    assert missing.observed.isna().all()
    latest = out[(out.origin == "2011Q1") & (out.variable == "inflation")].iloc[0]
    assert latest.persistence_age == 2
    assert latest.persistence == frame.loc["2010Q3", "inflation"]


def test_longer_horizon_failure_does_not_replace_floor_with_clipping():
    def failing_longer(*args, **kwargs):
        bundle = linear_operator_stub(*args, **kwargs)
        bundle.constrained.binding[0] = True
        if kwargs["horizon"] == 16:
            bundle.status = "regime_cycle"
            bundle.floor[:] = np.nan
        return bundle

    out, diag = predictions(
        sample_frame(),
        solve(),
        window=24,
        horizon=8,
        check_horizon=16,
        windows=(("test", "2008Q4", "2008Q4", True),),
        forecaster=failing_longer,
    )
    assert out.floor.isna().all()
    assert out.linear.notna().all() and out.clipped.notna().all()
    assert set(diag.solver_status) == {"long_horizon_regime_cycle"}


def score_rows():
    """Two distant episodes with constant within-episode paired loss gaps."""
    rows = []
    for target, period, error in [
        ("2008Q4", "early", 2.0),
        ("2009Q1", "early", 2.0),
        ("2020Q2", "late", 4.0),
        ("2020Q3", "late", 4.0),
    ]:
        rows.append(
            {
                "mean_mode": "frozen",
                "observed_floor": 0.0,
                "variable": "rate",
                "horizon": 1,
                "period": period,
                "target": target,
                "low_rate_episode": True,
                "observed": 0.0,
                "linear": 0.0,
                "clipped": 0.0,
                "floor": error,
                "persistence": 0.0,
                "mean_forecast": 0.0,
                "binding_h1": False,
                "binding_within4": False,
                "binding_any": False,
                "inflation_change_h1": 0.0,
                "rate_change_h1": error,
            }
        )
    return pd.DataFrame(rows)


def test_pooled_bootstrap_never_joins_distant_episodes():
    result = scores(score_rows(), draws=30)
    row = result[result.period == "pooled_low_rate"].iloc[0]
    assert row.n_paired == 4
    assert row.mse_difference_vs_linear == pytest.approx(10.0)
    for block in (2, 4):
        assert row[f"mse_difference_vs_linear_block{block}_lo"] == pytest.approx(10.0)
        assert row[f"mse_difference_vs_linear_block{block}_hi"] == pytest.approx(10.0)


def test_failed_floor_keeps_full_baseline_and_paired_counts_separate():
    frame = score_rows()
    frame.loc[0, "floor"] = np.nan
    frame.loc[0, "linear"] = 10.0
    result = scores(frame, draws=20)
    row = result[result.period == "early"].iloc[0]
    assert row.n_observed == 2 and row.n_paired == 1
    assert row.failed_floor_targets == 1
    assert row.linear_n_full == 2
    assert row.linear_rmse == 0.0
    assert row.linear_full_rmse == pytest.approx(np.sqrt(50.0))


def test_missing_calendar_quarter_is_rejected():
    frame = sample_frame().drop(pd.Period("2001Q1"))
    with pytest.raises(ValueError, match="complete quarterly index"):
        predictions(frame, solve(), forecaster=linear_operator_stub)
