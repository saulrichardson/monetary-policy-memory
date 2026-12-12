"""Predefined conditional-guidance, compression and extraction comparisons."""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pandas as pd

from .interpretation import DATA, OUT, Client, classify, generate, run
from .labels import MODELS, request_body

TEXT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {"summary": {"type": "string"}},
    "required": ["summary"],
}
EXTRACT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {k: {"type": ["number", "null"]} for k in ["rho", "k", "b", "delta"]},
    "required": ["rho", "k", "b", "delta"],
}


def conditions(split):
    records = []
    thresholds = (
        [(6.5, 2.5), (5.0, 3.0), (7.0, 2.0), (4.5, 3.5)]
        if split == "development"
        else [(6.0, 2.75), (5.5, 3.25), (7.5, 2.25), (4.0, 3.75)]
    )
    for si, (u, p) in enumerate(thresholds):
        state_pairs = [
            ((u + 1, p - 1), (u - 1, p + 1)),
            ((u - 1, p + 1), (u + 1, p - 1)),
            ((u + 1, p - 1), (u + 2, p - 2)),
            ((u - 1, p - 1), (u - 2, p - 2)),
            ((u + 1, p + 1), (u - 1, p + 1)),
            ((u + 1, p - 1), (u + 1, p + 1)),
            ((u, p), (u + 0.1, p - 0.1)),
            ((u + 0.1, p), (u + 0.1, p + 0.1)),
            ((u + 1, p - 1), (u + 1, p - 1)),
            ((u - 1, p - 1), (u + 1, p - 1)),
            ((u + 1, p + 1), (u + 1, p + 2)),
            ((u - 1, p + 1), (u - 1, p + 1)),
        ]
        qs: list[dict[str, Any]] = [
            {
                "id": j,
                "A": {"unemployment": a[0], "forecast_inflation": a[1]},
                "B": {"unemployment": b[0], "forecast_inflation": b[1]},
            }
            for j, (a, b) in enumerate(state_pairs)
        ]
        cond = f"unemployment is above {u}% and forecast inflation is at or below {p}%"
        texts = {
            "conditional_iff": f"The bank will keep the rate at 0 if and only if {cond}. Otherwise it will set 1.",
            "conditional_floor": f"The bank will keep the rate at 0 at least as long as {cond}. It has not specified its choice after either condition ceases to hold.",
            "conditional_plain": f"While {cond}, the rate must be 0. Outside that situation, either 0 or 1 is allowed; no further rule has been announced.",
            "forecast_only": f"Under its baseline outlook, where {cond}, the bank projects a rate of 0. This is a forecast, not a commitment or a rule for other circumstances.",
        }
        for variant, msg in texts.items():
            golds = []
            for q in qs:
                allowed = []
                for st in [q["A"], q["B"]]:
                    c = st["unemployment"] > u and st["forecast_inflation"] <= p
                    allowed.append(
                        [0 if c else 1]
                        if variant == "conditional_iff"
                        else ([0] if c and variant != "forecast_only" else [0, 1])
                    )
                dirs = {classify(a - b) for a in allowed[0] for b in allowed[1]}
                g = (
                    "equal"
                    if q["A"] == q["B"]
                    else (next(iter(dirs)) if len(dirs) == 1 else "undetermined")
                )
                golds.append(g)
            records.append(
                dict(
                    id=f"{split}_{si}_{variant}",
                    split=split,
                    setting=si,
                    variant=variant,
                    message="A fictional bank chooses between rates 0 and 1, using one deterministic rule common to the two states. "
                    + msg,
                    questions=qs,
                    gold=golds,
                )
            )
    return records


def summaries(split):
    client = Client(MODELS["gpt54"], budget=5, cache_dir=DATA / "summary_cache")
    records = []
    for rec in generate(split):
        if rec["variant"] != "plain":
            continue
        for length in [35, 65]:
            body = request_body(
                MODELS["gpt54"],
                "Summarize this fictional policy for a general reader. Preserve decision-relevant information. Use no more than "
                + str(length)
                + " words. Return the summary only in the specified JSON.",
                rec["message"],
                TEXT_SCHEMA,
                "policy_summary",
            )
            raw = client.complete(body)
            text = json.loads(raw["content"])["summary"]
            out = dict(rec)
            out.update(
                id=rec["id"] + f"_summary{length}",
                variant=f"summary{length}",
                message=text,
                summary_words=len(text.split()),
                summary_request=raw["key"],
            )
            records.append(out)
    return records


def extraction(records, models):
    clients = {m: Client(MODELS[m], budget=5, cache_dir=DATA / "extract_cache") for m in models}

    def one(item):
        rec, m = item
        body = request_body(
            MODELS[m],
            "Extract the explicitly stated coefficients of m = delta * previous_memory + inflation_gap; rate = rho * previous_rate + k * m + b * output_gap. Use null for any coefficient the text does not specify. Do not use outside knowledge.",
            rec["message"],
            EXTRACT_SCHEMA,
            "rule_coefficients",
        )
        raw = clients[m].complete(body)
        got = json.loads(raw["content"])
        truths = rec["parameters"].copy()
        if rec["variant"] == "missing_duration":
            truths["delta"] = None
        if rec["variant"] == "no_message":
            truths = {k: None for k in truths}
        ok = {
            k: got.get(k) == v
            if v is None
            else isinstance(got.get(k), (int, float)) and abs(got[k] - v) < 1e-9
            for k, v in truths.items()
        }
        # Symbolic predictions based on extracted coefficients, without a second LLM.
        preds = []
        for q in rec["questions"]:
            if q["A"] == q["B"]:
                preds.append("equal")
                continue
            if any(got.get(k) is None for k in ["rho", "k", "b"]):
                preds.append("undetermined")
                continue
            dirs = set()
            for d in [0, 1] if got.get("delta") is None else [got["delta"]]:
                A, B = q["A"], q["B"]
                v = (
                    got["rho"] * (A["previous_rate"] - B["previous_rate"])
                    + got["k"]
                    * (
                        A["inflation_gap"]
                        - B["inflation_gap"]
                        + d * (A["previous_memory"] - B["previous_memory"])
                    )
                    + got["b"] * (A["output_gap"] - B["output_gap"])
                )
                dirs.add(classify(v))
            preds.append(next(iter(dirs)) if len(dirs) == 1 else "undetermined")
        return dict(
            case_id=rec["id"],
            model=m,
            variant=rec["variant"],
            split=rec["split"],
            all_coefficients=all(ok.values()),
            **{k + "_correct": v for k, v in ok.items()},
            symbolic_correct=sum(a == b for a, b in zip(preds, rec["gold"], strict=True)),
            n=len(preds),
            extracted=json.dumps(got),
            request_hash=raw["key"],
        )

    with ThreadPoolExecutor(max_workers=6) as ex:
        return pd.DataFrame(ex.map(one, [(r, m) for r in records for m in models]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("kind", choices=["conditions", "summaries", "extraction"])
    p.add_argument("--split", default="development")
    p.add_argument("--models", nargs="+", default=["gpt54", "gemini38f"])
    a = p.parse_args()
    if a.kind == "extraction":
        records = generate(a.split)
        path = DATA / f"{a.split}_summaries.json"
        if path.exists():
            records += json.loads(path.read_text())
        df = extraction(records, a.models)
        df.to_csv(OUT / f"{a.split}_extraction.csv", index=False)
        print(
            df.groupby(["model", "variant"])[["all_coefficients", "symbolic_correct"]]
            .mean()
            .to_string()
        )
        return
    records = conditions(a.split) if a.kind == "conditions" else summaries(a.split)
    path = DATA / f"{a.split}_{a.kind}.json"
    serialized = json.dumps(records, indent=2)
    if path.exists() and path.read_text() != serialized:
        raise RuntimeError("Frozen cases changed")
    path.write_text(serialized)
    df = run(records, a.models)
    df.to_csv(OUT / f"{a.split}_{a.kind}_scores.csv", index=False)
    print(df.groupby(["model", "variant"]).correct.agg(["mean", "sum", "count"]).to_string())


if __name__ == "__main__":
    main()
