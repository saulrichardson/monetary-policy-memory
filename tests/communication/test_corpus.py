"""Offline tests for the FOMC statement corpus builder (no network access)."""

from __future__ import annotations

from pathlib import Path

import pytest

from communication_beliefs.corpus import (
    PoliteFetcher,
    StatementLink,
    assign_ids,
    classify_paragraphs,
    date_from_url,
    extract_statement,
    parse_calendar_page,
    parse_historical_page,
    split_paragraphs,
)

FIXTURES = Path(__file__).parent / "fixtures"
RESIDUE = ("Skip to main", "Last Update", "Last update", "Back to Top", "For media inquiries",
           "Implementation Note", "For immediate release", "For release at", "Share",
           "Monetary policy", "News and events", "trackingToken")


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("fixture", "opening", "closing", "votes_start", "title"),
    [
        (
            "statement_2003-01-29.html",
            "The Federal Open Market Committee decided today to keep its target",
            "for the foreseeable future.",
            "Voting for the FOMC monetary policy action were Alan Greenspan",
            "FOMC statement",
        ),
        (
            "statement_2012-01-25.html",
            "Information received since the Federal Open Market Committee met in December",
            "in a context of price stability.",
            "Voting for the FOMC monetary policy action were: Ben S. Bernanke",
            "Federal Reserve issues FOMC statement",
        ),
        (
            "statement_2024-01-31.html",
            "Recent indicators suggest that economic activity has been expanding",
            "and financial and international developments.",
            "Voting for the monetary policy action were Jerome H. Powell",
            "Federal Reserve issues FOMC statement",
        ),
    ],
)
def test_extraction_keeps_policy_text_and_separates_votes(
    fixture: str, opening: str, closing: str, votes_start: str, title: str
) -> None:
    stmt = extract_statement(_load(fixture))
    assert stmt.title == title
    assert stmt.paragraphs, "no policy paragraphs extracted"
    assert stmt.paragraphs[0].startswith(opening)
    assert stmt.text.rstrip().endswith(closing)
    assert stmt.votes_text.startswith(votes_start)
    assert "Voting" not in stmt.text
    for marker in RESIDUE:
        assert marker not in stmt.text, marker
    assert all("\n" not in p and p == p.strip() for p in stmt.paragraphs)


def test_paragraph_counts_match_page_structure() -> None:
    assert len(extract_statement(_load("statement_2003-01-29.html")).paragraphs) == 3
    assert len(extract_statement(_load("statement_2012-01-25.html")).paragraphs) == 4
    assert len(extract_statement(_load("statement_2024-01-31.html")).paragraphs) == 4


def test_dissent_stays_in_votes_field() -> None:
    stmt = extract_statement(_load("statement_2012-01-25.html"))
    assert "Voting against the action was Jeffrey M. Lacker" in stmt.votes_text
    assert "Lacker" not in stmt.text


def test_release_date_and_implementation_note() -> None:
    legacy = extract_statement(_load("statement_2003-01-29.html"))
    modern = extract_statement(_load("statement_2024-01-31.html"))
    assert legacy.release_date_text == "January 29, 2003"
    assert modern.release_date_text == "January 31, 2024"
    assert modern.implementation_note_href == (
        "https://www.federalreserve.gov/newsevents/pressreleases/monetary20240131a1.htm"
    )
    assert legacy.implementation_note_href is None


def test_classify_moves_discount_rate_paragraphs_and_drops_boilerplate() -> None:
    blocks = [
        "For immediate release",
        "The Committee decided today to lower its target for the federal funds rate.",
        "Voting for the FOMC monetary policy action were: A; B; and C.",
        "Voting against the action was D, who preferred no change.",
        "In a related action, the Board of Governors approved a decrease in the discount rate.",
        "For media inquiries, call 202-452-2955.",
        "Implementation Note issued January 31, 2024",
        "2003 Monetary policy",
    ]
    policy, votes, related = classify_paragraphs(blocks)
    assert policy == [blocks[1]]
    assert votes == blocks[2:4]
    assert related == [blocks[4]]


def test_split_paragraphs() -> None:
    assert split_paragraphs("One  line.\n\n\nTwo\nlines.\n \n") == ["One line.", "Two lines."]


HISTORICAL_SNIPPET = """
<div class="panel"><div class="panel-heading"><h5>January 3 Conference Call - 2001</h5></div>
<p><a href="/boarddocs/press/general/2001/20010103/default.htm">Statement</a></p></div>
<div class="panel"><h5 class="panel-heading">January 30-31 Meeting - 2001</h5>
<p><a href="/boarddocs/press/general/2001/20010131/default.htm">Statement</a></p>
<p><a href="/fomc/minutes/20010131.htm">Minutes</a></p></div>
<div class="panel"><h5 class="panel-heading">March 2 (unscheduled) Meeting - 2020</h5>
<p><a href="/newsevents/pressreleases/monetary20200303a.htm">Statement</a></p>
<p><a href="/newsevents/pressreleases/monetary20200303b.htm">Statement on Longer-Run Goals</a></p>
</div>
"""

CALENDAR_SNIPPET = """
<div class="panel-heading"><h4><a id="1">2024 FOMC Meetings</a></h4></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month"><strong>January</strong></div>
<div class="fomc-meeting__date">30-31</div><div>
<strong>Statement:</strong><br>
<a href="/monetarypolicy/files/monetary20240131a1.pdf">PDF</a> |
<a href="/newsevents/pressreleases/monetary20240131a.htm">HTML</a><br>
<a href="/newsevents/pressreleases/monetary20240131a1.htm">Implementation Note</a></div>
<strong>Minutes:</strong><a href="/monetarypolicy/fomcminutes20240131.htm">HTML</a></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month"><strong>August</strong></div>
<div class="fomc-meeting__date">22 (notation vote)</div>
<a href="/newsevents/pressreleases/monetary20240822a.htm">Statement on Longer-Run Goals</a></div>
<div class="panel-heading"><h4><a id="2">2026 FOMC Meetings</a></h4></div>
<div class="row fomc-meeting"><div class="fomc-meeting__month"><strong>January</strong></div>
<div class="fomc-meeting__date">27-28</div><div><strong>Statement:</strong><br>
<a href="/newsevents/pressreleases/monetary20260128a.htm">HTML</a></div></div>
"""


def test_parse_historical_page_flags_unscheduled_and_skips_other_links() -> None:
    links = parse_historical_page(HISTORICAL_SNIPPET, "page")
    assert [(lk.date, lk.scheduled) for lk in links] == [
        ("2001-01-03", False),
        ("2001-01-31", True),
        ("2020-03-03", False),
    ]
    assert links[1].url == (
        "https://www.federalreserve.gov/boarddocs/press/general/2001/20010131/default.htm"
    )
    assert links[0].meeting_label == "January 3 Conference Call"


def test_parse_calendar_page_restricts_years_and_records_implementation_note() -> None:
    links = parse_calendar_page(CALENDAR_SNIPPET, years=[2024])
    assert len(links) == 1
    link = links[0]
    assert link.date == "2024-01-31" and link.scheduled
    assert link.url.endswith("/newsevents/pressreleases/monetary20240131a.htm")
    assert link.implementation_note_url is not None
    assert link.implementation_note_url.endswith("monetary20240131a1.htm")


def test_assign_ids_dedupes_and_suffixes_same_day() -> None:
    def mk(url: str) -> StatementLink:
        return StatementLink(date_from_url(url) or "", url, False, "x", "p")

    links = [
        mk("https://www.federalreserve.gov/newsevents/press/monetary/20080122b.htm"),
        mk("https://www.federalreserve.gov/newsevents/press/monetary/20080122b.htm"),
        mk("https://www.federalreserve.gov/newsevents/pressreleases/monetary20100509a.htm"),
        mk("https://www.federalreserve.gov/newsevents/pressreleases/monetary20100509b.htm"),
    ]
    assert [sid for sid, _ in assign_ids(links)] == ["20080122", "20100509a", "20100509b"]


def test_fetcher_refuses_other_hosts_and_fast_rates(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        PoliteFetcher(min_interval=0.5)
    with pytest.raises(ValueError):
        PoliteFetcher().get("https://example.com/x.htm", tmp_path / "x.html")
