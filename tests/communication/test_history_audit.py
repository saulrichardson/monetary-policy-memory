"""Checks for historical event identity and source-selection errors."""

import json

import pandas as pd
import pytest

from communication_beliefs.history_corpus import BASE
from communication_beliefs.history_measure import load
from communication_beliefs.text_validation import jk_series, statement_series


def test_two_events_same_day_do_not_multiply_market_sample():
    data = jk_series()
    assert not data.date.duplicated().any()
    event = data[data.date.eq("2005-05-03")]
    assert len(event) == 1
    assert event.iloc[0].event_time.hour == 14
    assert event.iloc[0].event_time.minute == 15
    assert event.iloc[0]["MP_median"] == pytest.approx(0.004132, abs=1e-6)


def test_official_date_overrides_misleading_url():
    data = pd.DataFrame(
        [
            {
                "statement_id": "20070618",
                "date": "2007-06-18",
                "future_rate_policy": False,
                "b_type": "none",
                "b_direction": "unchanged",
            }
        ]
    )
    assert statement_series(data).iloc[0].date == "2007-06-28"


def test_history_excludes_empty_announcement_and_duplicate():
    rows = load()
    ids = {r["doc_id"] for r in rows}
    assert len(ids) == len(rows) == 326
    assert "fomc_statement_20070618" not in ids
    assert "fomc_statement_20250822" not in ids
    assert min(r["year"] for r in rows) == 1979


def test_framework_replacements_are_dated_full_text():
    rows = {r["doc_id"]: r for r in load()}
    audit = json.loads((BASE / "framework_repairs.json").read_text())
    assert len(audit) == 6
    for item in audit:
        assert rows[item["doc_id"]]["extracted_words"] > 400
    r = rows["longer_run_goals_20250822"]
    assert "August 22, 2025" in r["text"]
    assert "January 27, 2026" not in r["text"]
