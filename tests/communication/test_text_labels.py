"""Tests for the LLM labelling pipeline and its validation code (no API calls)."""

import json
import math

import numpy as np
import pandas as pd
import pytest

from communication_beliefs import labels as L
from communication_beliefs import text_validation as V


def _item(i, **kw):
    base = {"index": i, "topics": ["future_policy"], "future_rate_policy": True,
            "b_type": "none", "b_conditional": "no", "b_generic_data_dependence": False,
            "b_direction": "unchanged", "b_evidence": "", "c_memory": "no",
            "c_direction": "not_applicable", "c_explicitness": "not_applicable",
            "c_overshoot_without_history": False, "c_evidence": "", "d_mechanism": "no",
            "d_expectations_channel": False, "d_evidence": "", "e_uncertainty": "no",
            "e_evidence": "", "rule_ids": []}
    base.update(kw)
    return base


def test_codebook_excerpt_covers_a_to_e_only():
    text = L.codebook_excerpt()
    for head in ("### A.", "### B.", "### C.", "### D.", "### E."):
        assert head in text
    assert "### F." not in text and "## Process" not in text
    assert "not** the statement date" in text


def test_schema_is_strict():
    props = L.SENTENCE_SCHEMA["properties"]
    assert set(L.SENTENCE_SCHEMA["required"]) == set(props)
    assert L.SENTENCE_SCHEMA["additionalProperties"] is False


def test_user_prompt_has_no_date():
    p = L.user_prompt("A. B.", ["A.", "B."])
    assert "[0] A." in p and "[1] B." in p
    assert "20" not in p


def test_request_body_never_contains_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-secret")
    body = L.request_body(L.MODELS["gpt54"], "sys", "user")
    assert "sk-test-secret" not in json.dumps(body)
    assert body["response_format"]["json_schema"]["strict"] is True


def test_span_offsets_normalises_quotes_and_space():
    s = "The Committee’s  policy will remain accommodative for some time."
    assert L.span_offsets(s, "Committee's policy") is not None
    assert L.span_offsets(s, "for some time") is not None
    assert L.span_offsets(s, "for a long time") is None
    assert L.span_offsets(s, "  ") is None


def test_parse_response_marks_span_failure_and_missing():
    sents = ["Policy will stay low for some time.", "Risks remain."]
    content = json.dumps({"sentences": [
        _item(0, b_type="qualitative_duration", b_evidence="for a while")]})
    rows = L.parse_response(content, sents)
    assert rows[0]["b_type"] == "span_failure"
    assert rows[1]["status"] == "missing"
    ok = json.dumps({"sentences": [
        _item(0, b_type="qualitative_duration", b_evidence="for some time"),
        _item(1, e_uncertainty="yes", e_evidence="Risks")]})
    rows = L.parse_response(ok, sents)
    assert rows[0]["b_type"] == "qualitative_duration"
    assert rows[0]["b_evidence_start"] == sents[0].index("for some time")
    assert rows[1]["e_uncertainty"] == "yes"


def test_parse_response_bad_json():
    rows = L.parse_response("{not json", ["a", "b"])
    assert [r["status"] for r in rows] == ["parse_failure", "parse_failure"]


def test_cost_of_uses_cached_price():
    spec = L.MODELS["gpt54"]
    usage = {"prompt_tokens": 1_000_000, "completion_tokens": 0,
             "prompt_tokens_details": {"cached_tokens": 1_000_000}}
    assert L.cost_of(spec, usage) == pytest.approx(spec.price_cached)
    assert L.cost_of(spec, {"cost": 0.5}) == 0.5


def test_client_uses_cache_offline(tmp_path):
    spec = L.MODELS["dsv41f"]
    c = L.Client(spec, cache_dir=tmp_path, offline=True)
    body = L.request_body(spec, "s", "u")
    with pytest.raises(KeyError):
        c.complete(body)
    rec = {"key": c.key(body, ""), "content": "{}", "cost": 0.0}
    (tmp_path / "dsv41f.jsonl").write_text(json.dumps(rec) + "\n")
    c2 = L.Client(spec, cache_dir=tmp_path, offline=True)
    assert c2.complete(body)["content"] == "{}"


def test_krippendorff_reference_example():
    # Krippendorff (2011), "Computing Krippendorff's alpha-reliability", nominal example: 0.743.
    n = np.nan
    a = [1, 2, 3, 3, 2, 1, 4, 1, 2, n, n, n]
    b = [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, n, 3]
    c = [n, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, n]
    d = [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, n]
    data = np.array([a, b, c, d], dtype=object).T
    assert V.krippendorff_nominal(data) == pytest.approx(0.743, abs=1e-3)


def test_krippendorff_perfect_and_strings():
    data = np.array([["yes", "yes"], ["no", "no"], ["yes", "yes"]], dtype=object)
    assert V.krippendorff_nominal(data) == pytest.approx(1.0)


def test_wilson():
    lo, hi = V.wilson(8, 10)
    assert 0.49 < lo < 0.5 and 0.94 < hi < 0.95
    assert all(math.isnan(x) for x in V.wilson(0, 0))


@pytest.mark.parametrize("sentence,expected", [
    ("The Committee anticipates that exceptionally low levels for the federal funds rate are "
     "likely to be warranted at least through mid-2013.", "calendar"),
    ("The Committee anticipates that this exceptionally low range for the federal funds rate "
     "will be appropriate at least as long as the unemployment rate remains above 6-1/2 percent.",
     "threshold"),
    ("The Committee anticipates that policy accommodation can be maintained for a considerable "
     "period.", "qualitative_duration"),
    ("Inflation rose.", "none"),
])
def test_keyword_baseline_b_type(sentence, expected):
    assert V.keyword_labels(sentence)["b_type"] == expected


def test_keyword_baseline_memory():
    s = ("With inflation running persistently below this longer-run goal, the Committee will aim "
         "to achieve inflation moderately above 2 percent for some time so that inflation "
         "averages 2 percent over time.")
    assert V.keyword_labels(s)["c_memory"] == "yes"


def test_anchors_and_v2_recall():
    df = pd.DataFrame({
        "sentence": ["Rates are likely to stay low at least through late 2014.",
                     "Rates will be appropriate as long as the unemployment rate remains above 6-1/2 percent.",
                     "Inflation was 2 percent."],
        "b_type": ["calendar", "qualitative_duration", "none"],
        "group_id": ["a", "b", "c"], "model": "m", "date": "2013-01-01",
        "sentence_id": ["1", "2", "3"]})
    assert list(V.anchors(df)) == ["calendar", "threshold", ""]
    out, _ = V.v2(df)
    rec = out.set_index("anchor")["recall_instances"]
    assert rec["calendar"] == 1.0 and rec["threshold"] == 0.0


def test_statement_series_explicitness_and_direction():
    df = pd.DataFrame({
        "statement_id": ["1", "1", "2"], "date": ["2012-01-25", "2012-01-25", "2012-03-13"],
        "sentence_id": ["a", "b", "c"], "future_rate_policy": [True, True, False],
        "b_type": ["calendar", "qualitative_direction", "none"],
        "b_direction": ["easier", "easier", "not_applicable"]})
    s = V.statement_series(df).set_index("statement_id")
    assert s.loc["1", "E"] == 3 and s.loc["1", "dir"] == -1
    assert s.loc["2", "E"] == 0 and s.loc["2", "dir"] == 0


def test_perm_diff_detects_shift():
    y = np.r_[np.ones(20) * 2.0, np.ones(20)]
    g = np.r_[np.ones(20, bool), np.zeros(20, bool)]
    diff, p = V._perm_diff(y, g, n=2000)
    assert diff == pytest.approx(1.0) and p < 0.01
