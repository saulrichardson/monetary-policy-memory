"""Versioned broad-history prototype, using a published corpus with source provenance."""

from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

import pandas as pd
import requests

from .labels import ROOT

BASE = ROOT / "data/communication/history"
OUT = ROOT / "results/communication/history"


class Body(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if self.depth:
            self.depth += tag not in ["br", "hr", "img", "input", "meta", "link"]
            self.parts.append("\n" if tag in ["p", "div", "br"] else "")
        elif "data-pagefind-body" in dict(attrs):
            self.depth = 1

    def handle_endtag(self, tag):
        if self.depth:
            self.depth -= 1
            self.parts.append("\n" if tag in ["p", "div"] else "")

    def handle_data(self, data):
        if self.depth:
            self.parts.append(data)


def selection():
    if not (BASE / "raw/metadata.csv").exists():
        return pd.read_csv(BASE / "selected_metadata.csv").fillna("")
    m = pd.read_csv(BASE / "raw/metadata.csv").fillna("")
    m = m[m.date.between("1979-01-01", "2025-12-31")].copy()
    m["year"] = m.date.str[:4].astype(int)
    rows = []
    for c in [
        "fomc_statements",
        "monetary_policy_reports",
        "press_conferences",
        "longer_run_goals",
    ]:
        d = m[m.channel == c].sort_values(["date", "doc_id"])
        if c in ["monetary_policy_reports", "press_conferences"]:
            d = d.groupby("year", as_index=False).first()
        rows.append(d)
    out = pd.concat(rows).sort_values(["channel", "date"])
    return out


def acquire():
    BASE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    selected = selection()
    selected.to_csv(BASE / "selected_metadata.csv", index=False)

    def one(row):
        row = dict(row)
        p = BASE / "raw" / f"{row['doc_id']}.html"
        url = "https://whenthefedspeaks.com/doc/" + row["doc_id"]
        if not p.exists():
            time.sleep(0.35)
            r = requests.get(url, timeout=45)
            r.raise_for_status()
            p.write_bytes(r.content)
        h = p.read_text()
        parser = Body()
        parser.feed(h)
        text = "\n".join(
            re.sub(r"\s+", " ", v).strip() for v in "".join(parser.parts).splitlines() if v.strip()
        )
        row.update(
            text=text,
            extracted_words=len(text.split()),
            corpus_url=url,
            html_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
        )
        if len(text.split()) < 30:
            row["extraction_status"] = "too_short"
        else:
            row["extraction_status"] = "ok"
        return row

    with ThreadPoolExecutor(max_workers=3) as ex:
        records = []
        for n, row in enumerate(ex.map(one, selected.to_dict("records"))):
            records.append(row)
            if n % 40 == 0:
                print("Acquired", n + 1, "/", len(selected), flush=True)
    (BASE / "documents.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n")
    meta = pd.DataFrame(records).drop(columns="text")
    meta.to_csv(OUT / "corpus_inventory.csv", index=False)
    print(
        meta.groupby("channel")
        .agg(
            n=("doc_id", "size"),
            start=("date", "min"),
            end=("date", "max"),
            words=("extracted_words", "sum"),
        )
        .to_string(),
        flush=True,
    )
    return records


if __name__ == "__main__":
    acquire()
