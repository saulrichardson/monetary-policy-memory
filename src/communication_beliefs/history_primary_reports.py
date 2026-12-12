"""Resolve annual report records to full primary PDFs, preserving the initial corpus."""

from __future__ import annotations

import hashlib
import io
import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

import requests
from pypdf import PdfReader

from .history_corpus import BASE, OUT
from .history_measure import load


def main():
    index = "https://www.federalreserve.gov/monetarypolicy/publications/mpr_default.htm"
    html = requests.get(index, timeout=45).text
    (BASE / "raw/primary_report_index.html").write_text(html)
    official = {}
    for year, part in re.findall(r"<h4>(\d{4})</h4>(.*?)(?=<h4>|$)", html, re.S):
        links = re.findall(r'href="([^"]+\.pdf)"[^>]*>PDF</a>', part)
        if links:
            official[int(year)] = urljoin(index, links[0])
    records = [r for r in load() if r["channel"] == "monetary_policy_reports"]

    def one(r):
        r = r.copy()
        url = official.get(r["year"], r["source_url"]) if r["year"] >= 1997 else r["source_url"]
        assert url.endswith(".pdf"), url
        p = BASE / "raw" / (r["doc_id"] + "_full_primary.pdf")
        if not p.exists():
            response = requests.get(url, timeout=90)
            response.raise_for_status()
            p.write_bytes(response.content)
        data = p.read_bytes()
        reader = PdfReader(io.BytesIO(data))
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        r.update(
            initial_source_url=r["source_url"],
            initial_words=r["extracted_words"],
            source_url=url,
            text=text,
            extracted_words=len(text.split()),
            pdf_pages=len(reader.pages),
            pdf_sha256=hashlib.sha256(data).hexdigest(),
            text_sha256=hashlib.sha256(text.encode()).hexdigest(),
        )
        if r["year"] == 2015:
            r["date"] = "2015-02-24"
            r["date_correction"] = (
                "Initial archive URL was the 2016 chart-description page with a 2015 filename."
            )
        return r

    with ThreadPoolExecutor(max_workers=4) as ex:
        out = list(ex.map(one, records))
    (BASE / "primary_reports.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))
    (OUT / "primary_report_audit.json").write_text(
        json.dumps([{k: v for k, v in r.items() if k != "text"} for r in out], indent=2)
    )
    print("Primary reports", len(out), "words", sum(r["extracted_words"] for r in out))


if __name__ == "__main__":
    main()
