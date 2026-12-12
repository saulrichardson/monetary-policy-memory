"""Reproducible corpus of FOMC post-meeting policy statements (2000-2025).

The module has four layers, each usable on its own:

(a) Discovery -- :func:`parse_historical_page` and :func:`parse_calendar_page` turn the
    federalreserve.gov meeting index pages into :class:`StatementLink` records.  Years
    2000-2020 come from ``/monetarypolicy/fomchistoricalYYYY.htm``; 2021 onward from
    ``/monetarypolicy/fomccalendars.htm``.  Unscheduled meetings, conference calls and
    notation votes that produced a statement are kept and flagged ``scheduled=False``.
(b) Fetching -- :class:`PoliteFetcher` downloads pages from www.federalreserve.gov only,
    waits at least one second between requests, sends a generic User-Agent, and caches the
    raw bytes (plus a JSON sidecar with the fetch time and final URL) on disk.  Statement
    pages are cached under ``data/communication/raw/fomc_statements/<id>.html``.
(c) Extraction -- :func:`extract_statement` is a pure function from raw HTML to an
    :class:`ExtractedStatement`: main body only, with navigation, release headers,
    "For media inquiries", implementation-note links and footers removed, roll-call
    paragraphs moved to ``votes_text`` and Board discount-rate paragraphs moved to
    ``related_actions_text``.
(d) Paragraph splitting -- paragraphs follow the page's block structure (``<p>``, ``<div>``,
    table cells, double ``<br>``); :func:`split_paragraphs` splits plain text on blank lines.

Rebuild everything (uses the raw-HTML cache when present)::

    uv run python -m communication_beliefs.corpus

Pass ``--refresh`` to re-download every page.  Extraction is offline and deterministic
given the cached HTML.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

BASE_URL = "https://www.federalreserve.gov"
ALLOWED_HOST = "www.federalreserve.gov"
CALENDAR_URL = f"{BASE_URL}/monetarypolicy/fomccalendars.htm"
HISTORICAL_URL = BASE_URL + "/monetarypolicy/fomchistorical{year}.htm"
USER_AGENT = "research-corpus-builder/0.1"
MIN_INTERVAL_SECONDS = 1.5

FIRST_YEAR = 2000
LAST_YEAR = 2025
LAST_HISTORICAL_YEAR = 2020  # 2021+ are listed on the calendar page

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "communication" / "raw" / "fomc_statements"
OUT_DIR = PROJECT_ROOT / "data" / "communication" / "fomc_statements"

_DATE_IN_URL = re.compile(r"(\d{8})")
_WS = re.compile(r"\s+")

# Tags that end a text block.  <br> is handled separately (a double <br> ends a block).
_BLOCK_TAGS = frozenset(
    {
        "p", "div", "td", "th", "tr", "table", "li", "ul", "ol", "h1", "h2", "h3", "h4",
        "h5", "h6", "hr", "blockquote", "section", "article", "header", "footer", "form",
        "center", "dl", "dt", "dd", "pre",
    }
)
_LINKISH_TAGS = frozenset({"a", "b", "strong", "h1", "h2", "h3", "h4", "h5", "h6"})
_SKIP_DIV_IDS = frozenset({"relatedItems"})
_SKIP_DIV_CLASSES = ("panel-attachments", "relatedItems")
_FILE_NOTE = re.compile(r"\(\s*[\d.,]+\s*[KMG]B\s*\w*\s*\)", re.IGNORECASE)
_SKIP_TAGS = frozenset({"script", "style", "noscript", "head", "title", "svg", "nav", "iframe"})
_VOID_TAGS = frozenset(
    {"br", "hr", "img", "input", "meta", "link", "area", "base", "col", "embed", "source",
     "wbr", "param", "track"}
)

# Paragraphs dropped outright (matched against whitespace-normalised text).
_BOILERPLATE = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"^for (immediate )?release\b",
        r"^release date\b",
        r"^for media inquiries",
        r"^implementation note issued\b",
        r"^(\d{4} )?monetary policy$",
        r"^home( \|.*)?$",
        r"^accessibility$",
        r"^last update\b",
        r"^skip to main content$",
        r"^back to top$",
        r"^return to top$",
        r"^share$",
        r"^\d{4} monetary policy$",
        r"^(board of governors of the )?federal reserve system$",
        r"^press release$",
    )
]
_VOTES = re.compile(r"^(voting\b|absent and not voting\b|not voting\b)", re.IGNORECASE)
_RELATED_ACTIONS = re.compile(
    r"^(in (a )?related actions?,|in taking (the|this|these) (discount rate )?actions?,"
    r"|in taking the discount rate action\b)",
    re.IGNORECASE,
)
_IMPLEMENTATION_NOTE_HREF = re.compile(
    r"""<a[^>]+href=["']([^"']+)["'][^>]*>\s*Implementation Note""", re.IGNORECASE
)


# --------------------------------------------------------------------------------------
# Data structures
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class StatementLink:
    """A statement discovered on an index page."""

    date: str  # YYYY-MM-DD, taken from the statement URL (release date)
    url: str
    scheduled: bool
    meeting_label: str  # heading text on the index page, e.g. "March 15 (unscheduled) Meeting"
    source_page: str
    implementation_note_url: str | None = None


@dataclass
class ExtractedStatement:
    """Clean text pulled from one statement page."""

    title: str
    release_date_text: str
    paragraphs: list[str]
    votes_text: str
    related_actions_text: str
    implementation_note_href: str | None = None

    @property
    def text(self) -> str:
        return "\n\n".join(self.paragraphs)


@dataclass
class StatementRecord:
    """One line of ``statements.jsonl``."""

    id: str
    date: str
    url: str
    final_url: str
    scheduled: bool
    meeting_label: str
    title: str
    text: str
    paragraphs: list[str]
    votes_text: str
    related_actions_text: str
    n_words: int
    n_paragraphs: int
    sha256: str
    text_sha256: str
    retrieved_at: str
    implementation_note_url: str | None = None
    flags: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------------------
# Generic HTML helpers
# --------------------------------------------------------------------------------------


def normalize_ws(text: str) -> str:
    """Collapse whitespace (including non-breaking spaces) to single spaces."""
    return _WS.sub(" ", text.replace("\xa0", " ").replace("​", "")).strip()


def _attr(attrs: Sequence[tuple[str, str | None]], name: str) -> str:
    for key, value in attrs:
        if key == name:
            return value or ""
    return ""


def date_from_url(url: str) -> str | None:
    """Return ``YYYY-MM-DD`` for the first 8-digit run in ``url`` that parses as a date."""
    for match in _DATE_IN_URL.finditer(url):
        raw = match.group(1)
        try:
            return datetime.strptime(raw, "%Y%m%d").date().isoformat()
        except ValueError:
            continue
    return None


class _BlockParser(HTMLParser):
    """Turn HTML into text blocks, optionally restricted to a content region.

    ``region`` selects how the content region is found:
      * ``"article"`` -- inside ``<div id="article">``, the first non-heading column ``div``
        (the layout used by federalreserve.gov press releases since ~2006).
      * ``"body"`` -- everything inside ``<body>`` (legacy /boarddocs/ pages).
    """

    def __init__(self, region: str) -> None:
        super().__init__(convert_charrefs=True)
        self.region = region
        self.blocks: list[str] = []
        self._buf: list[str] = []
        self._skip_depth = 0
        self._stack: list[str] = []
        self._capture_depth: int | None = None  # stack depth of the capture container
        self._article_depth: int | None = None
        self._pending_br = False
        self._plain: list[str] = []  # block text outside links/bold/headings
        self._skip_div_depths: set[int] = set()
        self.title_parts: list[str] = []
        self.h3_title_parts: list[str] = []
        self.time_parts: list[str] = []
        self._in_title = False
        self._in_h3_title = False
        self._in_time = False

    # -- buffer management -------------------------------------------------------------
    def _flush(self) -> None:
        text = normalize_ws("".join(self._buf))
        # Drop link lists / bare headings: blocks with no plain text outside <a>, <b>,
        # <strong> or <h1-6> once file-size notes ("(61 KB PDF)") and punctuation go.
        plain = _FILE_NOTE.sub("", "".join(self._plain))
        if text and re.sub(r"[\W_]+", "", plain):
            self.blocks.append(text)
        self._buf = []
        self._plain = []
        self._pending_br = False

    @property
    def _capturing(self) -> bool:
        return self._capture_depth not in (None, -1) and self._skip_depth == 0

    # -- HTMLParser callbacks ----------------------------------------------------------
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag == "title":
            self._in_title = True
        if tag in _VOID_TAGS:
            self._void(tag)
            return
        self._stack.append(tag)
        depth = len(self._stack)
        cls = _attr(attrs, "class")
        if tag == "h3" and "title" in cls.split():
            self._in_h3_title = True
        if tag == "p" and "article__time" in cls.split():
            self._in_time = True
        if tag in _SKIP_TAGS and tag != "head":
            self._skip_depth += 1
        elif tag == "div" and (
            _attr(attrs, "id") in _SKIP_DIV_IDS or any(c in cls for c in _SKIP_DIV_CLASSES)
        ):
            self._skip_depth += 1
            self._skip_div_depths.add(depth)
        if self.region == "article":
            if tag == "div" and _attr(attrs, "id") == "article":
                self._article_depth = depth
            elif (
                tag == "div"
                and self._article_depth is not None
                and self._capture_depth is None
                and depth == self._article_depth + 1
                and "col-sm-8" in cls
                and "heading" not in cls
            ):
                self._capture_depth = depth
        elif self.region == "body" and tag == "body":
            self._capture_depth = depth
        if self._capturing and tag in _BLOCK_TAGS:
            self._flush()

    def _void(self, tag: str) -> None:
        if not self._capturing:
            return
        if tag == "br":
            if self._pending_br:
                self._flush()
            else:
                self._pending_br = True
                self._buf.append(" ")
        elif tag == "hr":
            self._flush()

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in _VOID_TAGS:
            self._void(tag)
        else:
            self.handle_starttag(tag, attrs)
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in _VOID_TAGS:
            return
        if tag == "title":
            self._in_title = False
        if tag == "h3":
            self._in_h3_title = False
        if tag == "p":
            self._in_time = False
        if tag not in self._stack:
            return  # stray end tag (common in legacy pages)
        # Pop up to and including the matching open tag (implicitly closes unclosed tags).
        while self._stack:
            open_tag = self._stack.pop()
            depth = len(self._stack) + 1
            if (open_tag in _SKIP_TAGS and open_tag != "head") or depth in self._skip_div_depths:
                self._skip_depth = max(0, self._skip_depth - 1)
                self._skip_div_depths.discard(depth)
            if self._capturing and open_tag in _BLOCK_TAGS:
                self._flush()
            if self._capture_depth is not None and depth == self._capture_depth:
                self._flush()
                self._capture_depth = -1  # capture finished; never restart
            if self._article_depth is not None and depth == self._article_depth:
                self._article_depth = None
            if open_tag == tag:
                break

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._in_h3_title:
            self.h3_title_parts.append(data)
        if self._in_time:
            self.time_parts.append(data)
        if self._capturing:
            if data.strip():
                self._pending_br = False
            self._buf.append(data)
            if not any(t in _LINKISH_TAGS for t in self._stack):
                self._plain.append(data)

    def close(self) -> None:
        super().close()
        if self._capturing:
            self._flush()


def html_to_blocks(html: str, region: str = "body") -> list[str]:
    """Return whitespace-normalised text blocks from ``html`` (see :class:`_BlockParser`)."""
    parser = _BlockParser(region)
    parser.feed(html)
    parser.close()
    return parser.blocks


# --------------------------------------------------------------------------------------
# (c) + (d) Extraction and paragraph splitting
# --------------------------------------------------------------------------------------


def is_boilerplate(paragraph: str) -> bool:
    """True for navigation, release headers, media contacts and implementation-note links."""
    return any(p.search(paragraph) for p in _BOILERPLATE)


def is_votes(paragraph: str) -> bool:
    """True for roll-call paragraphs ("Voting for ...", "Voting against ...")."""
    return bool(_VOTES.search(paragraph))


def is_related_action(paragraph: str) -> bool:
    """True for Board of Governors discount-rate paragraphs appended to the statement."""
    return bool(_RELATED_ACTIONS.search(paragraph))


def _legacy_trim(blocks: list[str]) -> list[str]:
    """Drop the header/footer of legacy /boarddocs/ pages around the statement body."""
    start = 0
    for i, block in enumerate(blocks[:12]):
        if re.match(r"^(for (immediate )?release|release date)\b", block, re.IGNORECASE):
            start = i + 1
    end = len(blocks)
    for i in range(start, len(blocks)):
        block = blocks[i]
        if re.match(r"^(\d{4} )?monetary policy$", block, re.IGNORECASE) or re.match(
            r"^(home \||last update)", block, re.IGNORECASE
        ):
            end = i
            break
    return blocks[start:end]


def _clean_title(raw: str) -> str:
    title = normalize_ws(raw)
    title = re.sub(r"^FRB:\s*Press Release\s*--\s*", "", title)
    title = re.sub(r"^Federal Reserve Board\s*-\s*", "", title)
    title = re.sub(r"\s*--\s*[A-Z][a-z]+ \d{1,2}, \d{4}$", "", title)
    return title


def classify_paragraphs(blocks: Iterable[str]) -> tuple[list[str], list[str], list[str]]:
    """Split blocks into (policy paragraphs, vote paragraphs, related-action paragraphs).

    Boilerplate blocks are dropped.  Any block after the first vote paragraph that is not
    itself a vote/related-action paragraph stays in the policy text (rare; flagged later).
    """
    policy: list[str] = []
    votes: list[str] = []
    related: list[str] = []
    for block in blocks:
        block = re.sub(r"\s*Return to text$", "", block)
        if not block or is_boilerplate(block):
            continue
        if is_votes(block):
            votes.append(block)
        elif is_related_action(block):
            related.append(block)
        else:
            policy.append(block)
    return policy, votes, related


def extract_statement(html: str) -> ExtractedStatement:
    """Extract the statement body, votes, and related actions from a statement page.

    Pure function of the HTML: no network or filesystem access.
    """
    modern = 'id="article"' in html or "id='article'" in html
    parser = _BlockParser("article" if modern else "body")
    parser.feed(html)
    parser.close()
    blocks = parser.blocks if modern else _legacy_trim(parser.blocks)
    policy, votes, related = classify_paragraphs(blocks)
    title = normalize_ws("".join(parser.h3_title_parts)) or _clean_title(
        "".join(parser.title_parts)
    )
    release = normalize_ws("".join(parser.time_parts))
    if not release:
        match = re.search(r"Release Date:\s*([A-Z][a-z]+ \d{1,2}, \d{4})", html)
        release = match.group(1) if match else ""
    note = _IMPLEMENTATION_NOTE_HREF.search(html)
    return ExtractedStatement(
        title=title,
        release_date_text=release,
        paragraphs=policy,
        votes_text="\n".join(votes),
        related_actions_text="\n".join(related),
        implementation_note_href=urljoin(BASE_URL, note.group(1)) if note else None,
    )


def split_paragraphs(text: str) -> list[str]:
    """Split plain text into paragraphs on blank lines, normalising whitespace."""
    return [normalize_ws(p) for p in re.split(r"\n\s*\n", text) if normalize_ws(p)]


def count_words(text: str) -> int:
    """Whitespace-token word count."""
    return len(text.split())


# --------------------------------------------------------------------------------------
# (a) Discovery
# --------------------------------------------------------------------------------------


class _LinkParser(HTMLParser):
    """Collect anchors with their text, plus heading / <strong> / date-cell context."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.events: list[tuple[str, str, str]] = []  # (kind, text, href)
        self._mode: str | None = None
        self._buf: list[str] = []
        self._href = ""
        self._depth_tag: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        cls = _attr(attrs, "class")
        if self._mode is not None:
            return
        if tag in {"h4", "h5"}:
            self._mode, self._depth_tag = "heading", tag
        elif tag == "strong":
            self._mode, self._depth_tag = "strong", tag
        elif tag == "div" and "fomc-meeting__date" in cls:
            self._mode, self._depth_tag = "mdate", tag
        elif tag == "a":
            self._mode, self._depth_tag = "a", tag
            self._href = _attr(attrs, "href")
        else:
            return
        self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if self._mode is not None and tag == self._depth_tag:
            text = normalize_ws("".join(self._buf))
            self.events.append((self._mode, text, self._href if self._mode == "a" else ""))
            self._mode = None
            self._depth_tag = None

    def handle_data(self, data: str) -> None:
        if self._mode is not None:
            self._buf.append(data)


def _link_events(html: str) -> list[tuple[str, str, str]]:
    parser = _LinkParser()
    parser.feed(html)
    parser.close()
    return parser.events


def _is_scheduled(label: str) -> bool:
    low = label.lower()
    return (
        "meeting" in low
        and "unscheduled" not in low
        and "conference call" not in low
        and "notation" not in low
    )


def parse_historical_page(html: str, page_url: str) -> list[StatementLink]:
    """Statement links from a ``fomchistoricalYYYY.htm`` page.

    A statement is an anchor whose text is exactly "Statement"; its meeting is the most
    recent ``<h5>`` heading.  "Implementation Note" anchors under the same heading are
    attached to that meeting's last statement.
    """
    links: list[StatementLink] = []
    heading = ""
    for kind, text, href in _link_events(html):
        if kind == "heading":
            heading = re.sub(r"\s*-\s*\d{4}$", "", text)
        elif kind == "a" and heading:
            url = urljoin(BASE_URL, href)
            if text == "Statement":
                date = date_from_url(url)
                if date is None:
                    continue
                links.append(
                    StatementLink(
                        date=date,
                        url=url,
                        scheduled=_is_scheduled(heading),
                        meeting_label=heading,
                        source_page=page_url,
                    )
                )
            elif text.lower().startswith("implementation note") and links:
                last = links[-1]
                if last.meeting_label == heading and last.implementation_note_url is None:
                    links[-1] = replace(last, implementation_note_url=url)
    return links


def parse_calendar_page(
    html: str, page_url: str = CALENDAR_URL, years: Iterable[int] | None = None
) -> list[StatementLink]:
    """Statement links from ``fomccalendars.htm``.

    The statement is the "HTML" anchor following a ``<strong>Statement:</strong>`` label.
    Meetings whose date cell mentions "unscheduled", "notation vote" or "conference call"
    are flagged ``scheduled=False``.
    """
    wanted = set(years) if years is not None else None
    links: list[StatementLink] = []
    year: int | None = None
    month = ""
    mdate = ""
    strong = ""
    for kind, text, href in _link_events(html):
        if kind == "heading":
            match = re.match(r"^(\d{4}) FOMC Meetings", text)
            if match:
                year = int(match.group(1))
            continue
        if year is None or (wanted is not None and year not in wanted):
            continue
        if kind == "strong":
            if text.rstrip(":") in _MONTHS:
                month, mdate, strong = text, "", ""
            else:
                strong = text
        elif kind == "mdate":
            mdate = text
        elif kind == "a":
            url = urljoin(BASE_URL, href)
            label = f"{month} {mdate}".strip()
            if strong == "Statement:" and text == "HTML":
                date = date_from_url(url)
                if date is None:
                    continue
                links.append(
                    StatementLink(
                        date=date,
                        url=url,
                        scheduled=_is_scheduled(f"{label} meeting"),
                        meeting_label=label,
                        source_page=page_url,
                    )
                )
                strong = ""
            elif text.lower().startswith("implementation note") and links:
                last = links[-1]
                if last.meeting_label == label and last.implementation_note_url is None:
                    links[-1] = replace(last, implementation_note_url=url)
    return links


_MONTHS = frozenset(
    {
        "January", "February", "March", "April", "May", "June", "July", "August",
        "September", "October", "November", "December", "Apr/May", "Jan/Feb", "Oct/Nov",
    }
)


def assign_ids(links: Sequence[StatementLink]) -> list[tuple[str, StatementLink]]:
    """De-duplicate by URL and assign ``YYYYMMDD`` ids (``a``/``b`` suffix on same-day clashes)."""
    seen: set[str] = set()
    unique: list[StatementLink] = []
    for link in sorted(links, key=lambda x: (x.date, x.url)):
        key = urlparse(link.url).path.rstrip("/").lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(link)
    per_day = Counter(link.date for link in unique)
    used: Counter[str] = Counter()
    out: list[tuple[str, StatementLink]] = []
    for link in unique:
        base = link.date.replace("-", "")
        if per_day[link.date] > 1:
            sid = base + "abcdefghij"[used[link.date]]
            used[link.date] += 1
        else:
            sid = base
        out.append((sid, link))
    return out


# --------------------------------------------------------------------------------------
# (b) Fetching with rate limiting and an on-disk cache
# --------------------------------------------------------------------------------------


@dataclass
class CachedPage:
    url: str
    final_url: str
    content: bytes
    retrieved_at: str
    from_cache: bool


class PoliteFetcher:
    """GET pages from www.federalreserve.gov with a minimum gap between requests."""

    def __init__(
        self,
        min_interval: float = MIN_INTERVAL_SECONDS,
        user_agent: str = USER_AGENT,
        refresh: bool = False,
        timeout: float = 30.0,
    ) -> None:
        if min_interval < 1.0:
            raise ValueError("min_interval must be at least one second")
        self.min_interval = min_interval
        self.refresh = refresh
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})
        self._last_request = 0.0
        self.n_requests = 0

    def _wait(self) -> None:
        gap = time.monotonic() - self._last_request
        if gap < self.min_interval:
            time.sleep(self.min_interval - gap)

    def get(self, url: str, cache_path: Path) -> CachedPage:
        """Return the page at ``url``, reading/writing ``cache_path`` (+ ``.meta.json``)."""
        if urlparse(url).netloc != ALLOWED_HOST:
            raise ValueError(f"refusing to fetch outside {ALLOWED_HOST}: {url}")
        meta_path = cache_path.with_suffix(".meta.json")
        if not self.refresh and cache_path.exists() and meta_path.exists():
            meta = json.loads(meta_path.read_text())
            return CachedPage(
                url=url,
                final_url=meta.get("final_url", url),
                content=cache_path.read_bytes(),
                retrieved_at=meta["retrieved_at"],
                from_cache=True,
            )
        response = None
        for attempt in range(3):
            self._wait()
            self._last_request = time.monotonic()
            self.n_requests += 1
            try:
                response = self.session.get(url, timeout=self.timeout)
            except requests.RequestException:
                if attempt == 2:
                    raise
                time.sleep(5.0 * (attempt + 1))
                continue
            if response.status_code < 500 and response.status_code != 429:
                break
            time.sleep(5.0 * (attempt + 1))
        assert response is not None
        response.raise_for_status()
        if urlparse(response.url).netloc != ALLOWED_HOST:
            raise ValueError(f"redirected outside {ALLOWED_HOST}: {response.url}")
        retrieved_at = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(response.content)
        meta = {
            "url": url,
            "final_url": response.url,
            "status": response.status_code,
            "retrieved_at": retrieved_at,
            "user_agent": self.session.headers["User-Agent"],
        }
        meta_path.write_text(json.dumps(meta, indent=2) + "\n")
        return CachedPage(url, response.url, response.content, retrieved_at, from_cache=False)


def decode_html(content: bytes) -> str:
    """Decode page bytes (UTF-8, falling back to Windows-1252 for legacy pages)."""
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("cp1252", errors="replace")


# --------------------------------------------------------------------------------------
# Corpus build
# --------------------------------------------------------------------------------------


def meeting_labels_historical(html: str) -> list[str]:
    """All meeting/call headings (year suffix removed) on a ``fomchistoricalYYYY.htm`` page."""
    labels = []
    for kind, text, _ in _link_events(html):
        if kind == "heading" and re.search(r"(meeting|conference call|notation)", text, re.I):
            labels.append(re.sub(r"\s*-\s*\d{4}$", "", text))
    return labels


def meeting_labels_calendar(html: str, years: Iterable[int]) -> list[tuple[int, str]]:
    """``(year, "Month dates")`` for every meeting row on ``fomccalendars.htm``."""
    wanted = set(years)
    out: list[tuple[int, str]] = []
    year: int | None = None
    month = ""
    for kind, text, _ in _link_events(html):
        if kind == "heading":
            match = re.match(r"^(\d{4}) FOMC Meetings", text)
            year = int(match.group(1)) if match else year
        elif year in wanted and kind == "strong" and text.rstrip(":") in _MONTHS:
            month = text
        elif year in wanted and kind == "mdate":
            out.append((year, f"{month} {text}".strip()))
    return out


@dataclass
class Discovery:
    links: list[StatementLink]
    meetings: list[tuple[int, str]]  # every (year, label) listed on the index pages
    without_statement: list[tuple[int, str]]  # listed meetings/calls with no statement link


def discover(
    fetcher: PoliteFetcher,
    raw_dir: Path = RAW_DIR,
    first_year: int = FIRST_YEAR,
    last_year: int = LAST_YEAR,
) -> Discovery:
    """Fetch the index pages and return every statement link in ``[first_year, last_year]``."""
    links: list[StatementLink] = []
    meetings: list[tuple[int, str]] = []
    missing: list[tuple[int, str]] = []

    def record(year_labels: list[tuple[int, str]], page_links: list[StatementLink]) -> None:
        have = {link.meeting_label for link in page_links}
        meetings.extend(year_labels)
        missing.extend((y, lab) for y, lab in year_labels if lab not in have)
        links.extend(page_links)

    for year in range(first_year, min(last_year, LAST_HISTORICAL_YEAR) + 1):
        url = HISTORICAL_URL.format(year=year)
        page = fetcher.get(url, raw_dir / "index" / f"fomchistorical{year}.html")
        html = decode_html(page.content)
        labels = [(year, label) for label in meeting_labels_historical(html)]
        record(labels, parse_historical_page(html, url))
    if last_year > LAST_HISTORICAL_YEAR:
        page = fetcher.get(CALENDAR_URL, raw_dir / "index" / "fomccalendars.html")
        html = decode_html(page.content)
        for year in range(max(first_year, LAST_HISTORICAL_YEAR + 1), last_year + 1):
            record(
                meeting_labels_calendar(html, [year]),
                parse_calendar_page(html, CALENDAR_URL, [year]),
            )
    links = [link for link in links if first_year <= int(link.date[:4]) <= last_year]
    return Discovery(links=links, meetings=meetings, without_statement=missing)


def build_record(sid: str, link: StatementLink, page: CachedPage) -> StatementRecord:
    """Combine a discovered link and its fetched page into a corpus record."""
    extracted = extract_statement(decode_html(page.content))
    text = extracted.text
    flags: list[str] = []
    if not extracted.votes_text:
        flags.append("no_votes_found")
    if not text:
        flags.append("empty_text")
    if re.search(r"skip to main|last update|back to top|for media inquiries", text, re.I):
        flags.append("navigation_residue")
    if not link.scheduled:
        flags.append("unscheduled")
    return StatementRecord(
        id=sid,
        date=link.date,
        url=link.url,
        final_url=page.final_url,
        scheduled=link.scheduled,
        meeting_label=link.meeting_label,
        title=extracted.title,
        text=text,
        paragraphs=extracted.paragraphs,
        votes_text=extracted.votes_text,
        related_actions_text=extracted.related_actions_text,
        n_words=count_words(text),
        n_paragraphs=len(extracted.paragraphs),
        sha256=hashlib.sha256(page.content).hexdigest(),
        text_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        retrieved_at=page.retrieved_at,
        implementation_note_url=link.implementation_note_url or extracted.implementation_note_href,
        flags=flags,
    )


MANIFEST_RULES = """\
## Extraction rules

1. **Discovery.** 2000-2020: every anchor whose text is exactly `Statement` on
   `/monetarypolicy/fomchistoricalYYYY.htm`, attributed to the preceding `<h5>` meeting
   heading. 2021-2025: the `HTML` link after `<strong>Statement:</strong>` on
   `/monetarypolicy/fomccalendars.htm`. Statements on Longer-Run Goals, minutes,
   implementation notes, projections and other press releases are not collected.
2. **Scheduled flag.** `scheduled=false` when the index heading/date cell says
   "unscheduled", "Conference Call" or "notation vote" (heading text kept in `meeting_label`).
3. **Date / id.** `date` is the release date encoded in the statement URL (it can differ
   from the meeting date, e.g. the 2008-01-21 call released 2008-01-22). `id` is `YYYYMMDD`,
   with an `a`/`b` suffix only if two statements share a release date.
4. **Main body.** Modern pages (`<div id="article">`): only the first non-heading
   `col-sm-8` column inside the article. Legacy `/boarddocs/` pages: the `<body>` text after
   the "For immediate release"/"Release Date" header and before the "YYYY Monetary policy"
   back-link / "Home | News and events" / "Last update" footer.
5. **Paragraphs** follow block markup (`<p>`, `<div>`, table cells, list items, headings,
   double `<br>`); whitespace and non-breaking spaces are collapsed.
6. **Dropped:** release headers ("For immediate release", "For release at ..."),
   "For media inquiries ...", "Implementation Note issued ..." links, share widgets,
   navigation, "Last Update", footers, "Related Information"/attachment panels, and any
   block whose only text is link, bold or heading text (link lists such as other central
   banks' releases or the New York Fed desk statements). Footnote "Return to text"
   back-links are stripped; footnote text itself is kept.
7. **`votes_text`:** paragraphs beginning "Voting ..." (including "Voting (by notation)")
   or "Absent and not voting ...", joined by newlines; removed from `text`.
8. **`related_actions_text`:** Board of Governors discount-rate paragraphs beginning
   "In a related action, ..." / "In taking the discount rate action, ..." /
   "In taking this action, ..."; removed from `text`. (Discount-rate sentences inside an
   FOMC paragraph, as in early-2000s first paragraphs, are left in `text`.)
9. `text` = policy paragraphs joined by a blank line; `n_words` = whitespace tokens of `text`.
10. `sha256` hashes the raw HTML as cached. `text_sha256` hashes the extracted text and is
    the stable fingerprint across re-downloads (see known issues).
"""

MANIFEST_KNOWN_ISSUES = """\
## Known issues

- Raw-HTML `sha256` is not stable across downloads: federalreserve.gov (Cloudflare) injects
  per-request script tokens into every page, so a `--refresh` rebuild changes `sha256` even
  when the statement is unchanged. Use `text_sha256` to compare content.
- Early-2000s releases combine the FOMC decision with the Board's discount-rate action in
  the first paragraph; only stand-alone discount-rate paragraphs go to `related_actions_text`.
- Releases before March 2002 do not list votes, so `votes_text` is empty for them (flag
  `no_votes_found`); the same flag appears on joint/coordinated releases without a roll call.
- Coverage follows the index pages: a release is included only if the year page or
  calendar links it as the meeting's/call's "Statement". Coordinated swap-line or liquidity
  announcements tied to calls that the index pages do not link as a statement (e.g. the
  2007-12-06, 2008-09-29 and 2011-11-28 calls) are therefore absent.
- Two "scheduled" index entries have no statement and are expected gaps, not misses:
  2003 "September 15 Meeting" (listed with only an agenda, transcript and materials; the
  policy statement is under the separate Sept. 16 meeting) and 2020 "March 17-18 (cancelled) Meeting" (replaced by the unscheduled
  March 15 meeting). 2020 therefore has 7 scheduled statements.
- Statement titles change over time ("FOMC statement", "FOMC statement and Board discount
  rate action", "Federal Reserve issues FOMC statement"); the 2019-10-11 release is titled
  "Statement Regarding Monetary Policy Implementation".
- 46 legacy URLs (2006-2010 `/newsevents/press/monetary/...`) redirect to
  `/newsevents/pressreleases/...`; `url` is the index link, `final_url` the page served.
- `implementation_note_url` is filled from the calendar (2021+) or from the "Implementation
  Note issued ..." link on the statement page; implementation notes are not downloaded.
- Some unscheduled releases are not rate decisions (e.g. 2008-03-11 liquidity facilities,
  2008-10-08 coordinated central-bank cut, swap-line statements); they are kept because the
  index page lists them as the call's FOMC statement. Filter on `scheduled` for a
  meeting-only panel.
"""


def render_manifest(
    records: Sequence[StatementRecord], found: Discovery, first_year: int, last_year: int
) -> str:
    """Render MANIFEST.md (counts, unscheduled list, coverage gaps, rules, known issues)."""
    by_year: dict[int, list[StatementRecord]] = {}
    for rec in records:
        by_year.setdefault(int(rec.date[:4]), []).append(rec)
    n_sched = sum(r.scheduled for r in records)
    retrieved = sorted(r.retrieved_at for r in records)
    lines = [
        "# FOMC post-meeting policy statements, "
        f"{first_year}-01 to {last_year}-12",
        "",
        "Generated by `src/communication_beliefs/corpus.py`; do not edit by hand.",
        "",
        "Rebuild (re-uses the raw-HTML cache in `data/communication/raw/fomc_statements/`; add",
        "`--refresh` to re-download, about 4-5 minutes at >=1.5 s between requests):",
        "",
        "```",
        "uv run python -m communication_beliefs.corpus",
        "```",
        "",
        f"- Records: **{len(records)}** ({n_sched} scheduled, {len(records) - n_sched} "
        "unscheduled/intermeeting)",
        f"- Raw pages retrieved: {retrieved[0] if retrieved else '-'} to "
        f"{retrieved[-1] if retrieved else '-'} (UTC)",
        "- Source: www.federalreserve.gov only; User-Agent `" + USER_AGENT + "`",
        "- Output: `statements.jsonl` (one JSON object per statement; fields: id, date, url,",
        "  final_url, scheduled, meeting_label, title, text, paragraphs, votes_text,",
        "  related_actions_text, n_words, n_paragraphs, sha256, text_sha256, retrieved_at,",
        "  implementation_note_url, flags)",
        "",
        "## Counts per year",
        "",
        "| Year | Scheduled | Unscheduled | Total | Mean words |",
        "|---:|---:|---:|---:|---:|",
    ]
    for year in sorted(by_year):
        recs = by_year[year]
        sched = sum(r.scheduled for r in recs)
        mean_words = sum(r.n_words for r in recs) / len(recs)
        lines.append(f"| {year} | {sched} | {len(recs) - sched} | {len(recs)} | {mean_words:.0f} |")
    lines += ["", "## Unscheduled / intermeeting statements", ""]
    lines += ["| id | Index label | Title |", "|---|---|---|"]
    for rec in records:
        if not rec.scheduled:
            lines.append(f"| {rec.id} | {rec.meeting_label} | {rec.title} |")
    lines += [
        "",
        "## Index entries with no statement link",
        "",
        "Meetings, conference calls and notation votes listed on the index pages for which no",
        "statement was linked (calls/votes normally issue none; a *scheduled* meeting here would",
        "be a coverage gap).",
        "",
    ]
    sched_missing = [(y, lab) for y, lab in found.without_statement if _is_scheduled(lab)
                     or (y > LAST_HISTORICAL_YEAR and _is_scheduled(f"{lab} meeting"))]
    lines.append(f"- Scheduled meetings without a statement: {len(sched_missing)}"
                 + (": " + "; ".join(f"{y} {lab}" for y, lab in sched_missing)
                    if sched_missing else ""))
    other = [(y, lab) for y, lab in found.without_statement if (y, lab) not in sched_missing]
    lines.append(f"- Unscheduled calls/votes without a statement: {len(other)}")
    for y, lab in other:
        lines.append(f"  - {y}: {lab}")
    flagged = [r for r in records if set(r.flags) - {"unscheduled"}]
    lines += ["", "## Record flags", ""]
    if flagged:
        for rec in flagged:
            lines.append(f"- {rec.id}: {', '.join(f for f in rec.flags if f != 'unscheduled')}")
    else:
        lines.append("- none")
    lines += ["", MANIFEST_RULES, MANIFEST_KNOWN_ISSUES]
    return "\n".join(lines).rstrip() + "\n"


def build_corpus(
    refresh: bool = False,
    raw_dir: Path = RAW_DIR,
    out_dir: Path = OUT_DIR,
    first_year: int = FIRST_YEAR,
    last_year: int = LAST_YEAR,
) -> list[StatementRecord]:
    """Discover, fetch (with cache), extract, and write ``statements.jsonl``."""
    fetcher = PoliteFetcher(refresh=refresh)
    found = discover(fetcher, raw_dir, first_year, last_year)
    records: list[StatementRecord] = []
    for sid, link in assign_ids(found.links):
        page = fetcher.get(link.url, raw_dir / f"{sid}.html")
        records.append(build_record(sid, link, page))
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "statements.jsonl").open("w", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")
    (out_dir / "MANIFEST.md").write_text(
        render_manifest(records, found, first_year, last_year)
    )
    print(
        f"wrote {len(records)} statements to {out_dir / 'statements.jsonl'} "
        f"({fetcher.n_requests} network requests)"
    )
    return records


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--refresh", action="store_true", help="re-download cached pages")
    parser.add_argument("--first-year", type=int, default=FIRST_YEAR)
    parser.add_argument("--last-year", type=int, default=LAST_YEAR)
    args = parser.parse_args(argv)
    build_corpus(refresh=args.refresh, first_year=args.first_year, last_year=args.last_year)


if __name__ == "__main__":
    main()
