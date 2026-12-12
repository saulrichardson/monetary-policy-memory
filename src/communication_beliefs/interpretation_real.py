"""Evidence-backed case audit of real statements; not a human accuracy benchmark."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .interpretation import DATA, OUT, Client
from .labels import MODELS, ROOT, request_body

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "memory_mentioned": {"type": "boolean"},
        "retention_fraction": {"type": ["number", "null"]},
        "memory_horizon_quarters": {"type": ["number", "null"]},
        "memory_evidence": {"type": "string"},
        "duration_evidence": {"type": "string"},
        "guidance_logic": {
            "type": "string",
            "enum": [
                "calendar",
                "necessary_conditions_only",
                "sufficient_trigger",
                "qualitative",
                "none",
            ],
        },
        "guidance_evidence": {"type": "string"},
    },
    "required": [
        "memory_mentioned",
        "retention_fraction",
        "memory_horizon_quarters",
        "memory_evidence",
        "duration_evidence",
        "guidance_logic",
        "guidance_evidence",
    ],
}
SYSTEM = """Extract only explicit policy commitments from this text. Memory means past inflation misses influence future policy, not simply past economic developments. A numeric unemployment threshold, inflation target, projection horizon, or calendar rate-guidance date is NOT a numerical inflation-memory horizon or retention coefficient. Use null when no numerical memory duration/retention is stated. Necessary conditions for a rate rise do not imply a sufficient trigger: "at least as long as" or "until" does not promise an immediate rise when a condition ceases. Copy exact contiguous evidence from the text; otherwise use empty strings. Do not use outside knowledge."""


def main():
    dates = [
        "20030812",
        "20110809",
        "20121212",
        "20140319",
        "20200916",
        "20211103",
        "20211215",
        "20220316",
    ]
    corpus = {
        r["id"]: r
        for r in map(
            json.loads,
            (ROOT / "data/communication/fomc_statements/statements.jsonl").read_text().splitlines(),
        )
    }
    cases = []
    for date in dates:
        r = corpus[date]
        # Whole statements preserve qualifiers, unlike isolated positive sentences.
        cases.append(
            {
                "id": date,
                "text": r["text"],
                "url": r["url"],
                "date": r["date"],
                "kind": "historical",
            }
        )
    # Explicit numeric positive controls distinguish recognition from always-null.
    for d in [0.4, 0.8, 0.95]:
        cases.append(
            {
                "id": f"control_{d}",
                "text": f"The fictional bank compensates for past inflation misses. Each quarter it retains {100 * d:g}% of the preceding quarter's inflation memory and adds the current inflation gap. This determines future policy.",
                "url": "",
                "date": "",
                "kind": "synthetic_positive",
            }
        )
    (DATA / "historical_cases.json").write_text(json.dumps(cases, indent=2))
    models = ["gpt54", "gemini38f"]
    clients = {m: Client(MODELS[m], budget=4, cache_dir=DATA / "historical_cache") for m in models}

    def one(item):
        r, m = item
        raw = clients[m].complete(
            request_body(MODELS[m], SYSTEM, r["text"], SCHEMA, "explicit_memory"),
            meta={"case_id": r["id"]},
        )
        got = json.loads(raw["content"])
        spans = all(
            not got[k] or got[k] in r["text"]
            for k in ["memory_evidence", "duration_evidence", "guidance_evidence"]
        )
        return {
            "case_id": r["id"],
            "model": m,
            "kind": r["kind"],
            "url": r["url"],
            **got,
            "verbatim_spans": spans,
            "request_hash": raw["key"],
        }

    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(one, [(r, m) for r in cases for m in models]))
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "historical_audit.csv", index=False)
    print(
        df[
            [
                "case_id",
                "model",
                "memory_mentioned",
                "retention_fraction",
                "memory_horizon_quarters",
                "guidance_logic",
                "verbatim_spans",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
