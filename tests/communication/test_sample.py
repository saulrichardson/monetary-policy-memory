"""Tests for sentence splitting and stratified sampling."""

import pandas as pd

from communication_beliefs.sample import (
    annotation_sheet,
    era_of,
    normalize,
    sentence_frame,
    split_sentences,
    stratified_sample,
)


def test_split_protects_abbreviations_and_decimals() -> None:
    p = ("The Committee decided to keep the target range at 0 to 1/4 percent. "
         "Inflation is running at 2.5 percent in the U.S. economy. "
         "Policy will remain accommodative until mid-2015.")
    out = split_sentences(p)
    assert len(out) == 3
    assert out[1] == "Inflation is running at 2.5 percent in the U.S. economy."


def test_normalize_groups_boilerplate_with_different_numbers() -> None:
    a = "The Committee decided to lower the target to 1-3/4 percent."
    b = "The Committee decided to lower the target to 2 percent."
    assert normalize(a) == normalize(b)


def test_era_boundaries() -> None:
    assert era_of("2007-12-11") == "2000-2007"
    assert era_of("2020-08-27") == "2020-2021"
    assert era_of("1999-12-21") is None


def _records() -> list[dict]:
    recs = []
    for year in range(2000, 2026):
        for m in (1, 6):
            recs.append({
                "id": f"{year}{m:02d}15", "date": f"{year}-{m:02d}-15",
                "paragraphs": [
                    "The Committee decided to keep the target range unchanged. "
                    f"Inflation averaged {year % 7} percent over time in year {year}.",
                    f"Unique sentence number {year}{m} about the outlook.",
                ],
            })
    return recs


def test_sample_is_group_level_reproducible_and_weighted() -> None:
    df = sentence_frame(_records())
    s1 = stratified_sample(df, per_era=6, seed=1)
    s2 = stratified_sample(df, per_era=6, seed=1)
    pd.testing.assert_frame_equal(s1, s2)
    assert s1["group_id"].is_unique
    assert (s1["inclusion_prob"] > 0).all() and (s1["inclusion_prob"] <= 1).all()
    assert set(s1["round"]) <= {"pilot", "main"}


def test_annotation_sheet_hides_screen_flags() -> None:
    df = sentence_frame(_records())
    sheet = annotation_sheet(stratified_sample(df, per_era=4, seed=2))
    assert not any(c.startswith("screen") for c in sheet.columns)
    assert (sheet["C_memory"] == "").all()
