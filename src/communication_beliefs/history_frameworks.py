"""Replace announcement stubs with the historically dated framework itself."""

from __future__ import annotations

import hashlib
import io
import json

import requests
from pypdf import PdfReader

from .history_corpus import BASE

PDFS = {
    "20180131": "201801",
    "20210127": "202101",
    "20220126": "202201",
    "20230201": "202301",
    "20240131": "202401",
    "20250822": "202508",
}


def main():
    records = [json.loads(line) for line in (BASE / "documents.jsonl").read_text().splitlines()]
    audit = []
    for r in records:
        suffix = r["doc_id"].removeprefix("longer_run_goals_")
        if r["channel"] != "longer_run_goals" or suffix not in PDFS:
            continue
        url = (
            "https://www.federalreserve.gov/monetarypolicy/files/FOMC_LongerRunGoals_"
            + PDFS[suffix]
            + ".pdf"
        )
        p = BASE / "raw" / (r["doc_id"] + "_primary.pdf")
        if not p.exists():
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            p.write_bytes(response.content)
        data = p.read_bytes()
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
        if suffix == "20250822":
            assert "August 22, 2025" in text and "January 27, 2026" not in text
        original = r.get("announcement_text", r["text"])
        audit.append(
            dict(
                doc_id=r["doc_id"],
                pdf_url=url,
                original_words=len(original.split()),
                replacement_words=len(text.split()),
                pdf_sha256=hashlib.sha256(data).hexdigest(),
            )
        )
        r.update(
            announcement_text=original,
            text=text,
            source_url=url,
            extracted_words=len(text.split()),
            text_sha256=hashlib.sha256(text.encode()).hexdigest(),
            source_repair="linked_primary_framework_pdf",
        )
    (BASE / "documents.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    (BASE / "framework_repairs.json").write_text(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
