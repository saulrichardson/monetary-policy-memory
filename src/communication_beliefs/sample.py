"""Sentence segmentation and stratified annotation sampling for FOMC statements.

Implements the sampling design in ``docs/communication/CODEBOOK.md``:

- The unit is a sentence, shown with its paragraph.
- Identical (normalized) sentences form one *boilerplate group*. Groups are
  sampled, not instances, so coders never label the same text twice.
- Strata are policy eras. Within each era, groups flagged by a keyword screen
  are oversampled. Every sampled group records its inclusion probability, so
  estimates can be reweighted.

The keyword screen is used **only** for sampling. It is never a label.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ERAS = (
    ("2000-2007", "2000-01-01", "2007-12-31"),
    ("2008-2015", "2008-01-01", "2015-12-31"),
    ("2016-2019", "2016-01-01", "2019-12-31"),
    ("2020-2021", "2020-01-01", "2021-12-31"),
    ("2022-2025", "2022-01-01", "2025-12-31"),
)

_ABBREV = (
    "U.S.", "U.K.", "Mr.", "Ms.", "Mrs.", "Dr.", "Jr.", "St.", "No.", "e.g.", "i.e.",
    "a.m.", "p.m.", "Jan.", "Feb.", "Mar.", "Apr.", "Aug.", "Sept.", "Sep.", "Oct.",
    "Nov.", "Dec.", "vs.", "Inc.", "Co.",
)
_PLACEHOLDER = "⁣"  # invisible separator, never present in source text

MEMORY_SCREEN = re.compile(
    r"\b(?:averag\w*|make[- ]up|moderately above|shortfall\w*|over time|"
    r"persistently below|below (?:its|the Committee's|our) (?:longer-run )?(?:goal|objective)|"
    r"running (?:persistently )?below)\b",
    re.I,
)
GUIDANCE_SCREEN = re.compile(
    r"\b(?:for some time|extended period|considerable (?:period|time)|until|at least through|"
    r"as long as|patient|measured|mid-20\d\d|late 20\d\d|through 20\d\d|"
    r"\d+(?:-\d/\d)? percent|appropriate to maintain|additional (?:policy )?firming|"
    r"further (?:increases|adjustments)|pace of)\b",
    re.I,
)


def split_sentences(paragraph: str) -> list[str]:
    """Split a statement paragraph into sentences.

    Uses a rule-based splitter tuned for FOMC prose. It protects common
    abbreviations and decimal numbers, and splits on ``.``, ``?`` or ``!``
    followed by whitespace and an uppercase letter, digit or quote.
    """
    text = re.sub(r"\s+", " ", paragraph).strip()
    if not text:
        return []
    for ab in _ABBREV:
        text = text.replace(ab, ab.replace(".", _PLACEHOLDER))
    text = re.sub(r"(?<=\d)\.(?=\d)", _PLACEHOLDER, text)
    parts = re.split(r"(?<=[.?!])[\"”']?\s+(?=[\"“A-Z0-9(])", text)
    return [p.replace(_PLACEHOLDER, ".").strip() for p in parts if p.strip()]


def normalize(sentence: str) -> str:
    """Normalization used to define boilerplate groups."""
    s = sentence.lower()
    s = re.sub(r"\d+(?:[.-]\d+)*(?:/\d+)?", "#", s)
    s = re.sub(r"[^a-z# ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def era_of(date: str) -> str | None:
    for name, start, end in ERAS:
        if start <= date <= end:
            return name
    return None


@dataclass(frozen=True)
class Sentence:
    sentence_id: str
    statement_id: str
    date: str
    era: str
    paragraph_index: int
    sentence_index: int
    paragraph: str
    sentence: str
    group_id: str


def iter_sentences(records: Iterable[dict]) -> Iterator[Sentence]:
    """Yield sentences from corpus records (``statements.jsonl`` schema)."""
    for rec in records:
        era = era_of(rec["date"])
        if era is None:
            continue
        for pi, para in enumerate(rec["paragraphs"]):
            for si, sent in enumerate(split_sentences(para)):
                gid = hashlib.sha1(normalize(sent).encode()).hexdigest()[:12]
                yield Sentence(f"{rec['id']}-p{pi}-s{si}", rec["id"], rec["date"], era,
                               pi, si, para, sent, gid)


def load_records(path: Path) -> list[dict]:
    with path.open() as fh:
        return [json.loads(line) for line in fh if line.strip()]


def sentence_frame(records: Iterable[dict]) -> pd.DataFrame:
    """All sentences with boilerplate-group sizes and screen flags."""
    df = pd.DataFrame([s.__dict__ for s in iter_sentences(records)])
    df["group_size"] = df.groupby("group_id")["sentence_id"].transform("size")
    df["screen_memory"] = df["sentence"].str.contains(MEMORY_SCREEN)
    df["screen_guidance"] = df["sentence"].str.contains(GUIDANCE_SCREEN)
    return df


def stratified_sample(df: pd.DataFrame, per_era: int = 58, screened_share: float = 0.5,
                      seed: int = 20261208, *,
                      rng: np.random.Generator | None = None) -> pd.DataFrame:
    """Sample boilerplate groups by era, oversampling screened groups.

    Each group is represented by its earliest occurrence and assigned to that
    occurrence's era. Within an era, up to ``screened_share * per_era``
    groups are drawn from screened groups and the rest from unscreened ones,
    uniformly without replacement. ``inclusion_prob`` is the within-cell
    sampling fraction.
    """
    if rng is None:
        rng = np.random.default_rng(seed)
    reps = (df.sort_values(["date", "paragraph_index", "sentence_index"])
              .drop_duplicates("group_id", keep="first").copy())
    reps["screened"] = reps["screen_memory"] | reps["screen_guidance"]
    out = []
    for era, _, _ in ERAS:
        e = reps[reps["era"] == era]
        n_scr = min(int(round(per_era * screened_share)), int(e["screened"].sum()))
        n_uns = min(per_era - n_scr, int((~e["screened"]).sum()))
        for flag, n in ((True, n_scr), (False, n_uns)):
            cell = e[e["screened"] == flag]
            if n == 0 or cell.empty:
                continue
            idx = rng.choice(len(cell), size=n, replace=False)
            take = cell.iloc[np.sort(idx)].copy()
            take["inclusion_prob"] = n / len(cell)
            take["cell_size"] = len(cell)
            out.append(take)
    sample = pd.concat(out).sort_values(["date", "paragraph_index", "sentence_index"])
    order = rng.permutation(len(sample))
    sample = sample.iloc[order].reset_index(drop=True)
    sample["round"] = "main"
    pilot = rng.choice(len(sample), size=min(40, len(sample)), replace=False)
    sample.loc[pilot, "round"] = "pilot"
    return sample


LABEL_COLUMNS = (
    "topic", "B_type", "B_conditional", "B_direction", "C_memory", "C_direction",
    "C_explicitness", "D_mechanism", "E_uncertainty", "flags", "evidence_spans",
    "rule_ids", "coder_id", "notes",
)


def annotation_sheet(sample: pd.DataFrame) -> pd.DataFrame:
    """Blank coder sheet. Screen flags are hidden to avoid anchoring coders."""
    keep = ["sentence_id", "round", "date", "paragraph", "sentence"]
    sheet = sample[keep].copy()
    for col in LABEL_COLUMNS:
        sheet[col] = ""
    return sheet


def main() -> None:
    """Draw the frozen v0.1 evaluation sample from the corpus (LLM-only labelling).

    Run: ``uv run python -m communication_beliefs.sample``
    """
    root = Path(__file__).resolve().parents[2]
    corpus = root / "data" / "communication" / "fomc_statements" / "statements.jsonl"
    out = root / "data" / "communication" / "annotations"
    out.mkdir(parents=True, exist_ok=True)
    df = sentence_frame(load_records(corpus))
    sample = stratified_sample(df)
    sample.to_csv(out / "sample_v0.1_design.csv", index=False)
    summary = (df.assign(screened=df.screen_memory | df.screen_guidance)
                 .groupby("era").agg(sentences=("sentence_id", "size"),
                                     groups=("group_id", "nunique"),
                                     screened=("screened", "sum")))
    summary["sampled"] = sample.groupby("era").size()
    summary["sampled_screened"] = (sample.assign(s=sample.screen_memory | sample.screen_guidance)
                                   .groupby("era")["s"].sum())
    summary.to_csv(out / "sample_v0.1_strata.csv")
    print(summary.to_string())
    print(f"total sampled {len(sample)}; pilot {int((sample['round'] == 'pilot').sum())}")


if __name__ == "__main__":
    main()
