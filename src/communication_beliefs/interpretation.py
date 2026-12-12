"""Exact-ground-truth experiments in policy interpretation. No human simulation."""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

from .labels import MODELS, request_body, sha
from .labels import Client as BaseClient


class Client(BaseClient):
    """Offline replay is mandatory when COMMUNICATION_OFFLINE=1."""

    def __init__(self, *args, **kwargs):
        kwargs["offline"] = os.environ.get("COMMUNICATION_OFFLINE") == "1"
        super().__init__(*args, **kwargs)


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/communication/interpretation"
OUT = ROOT / "results/communication/interpretation"
ANSWERS = ["A_higher", "B_higher", "equal", "undetermined"]
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "answers": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "id": {"type": "integer"},
                    "answer": {"type": "string", "enum": ANSWERS},
                },
                "required": ["id", "answer"],
            },
        }
    },
    "required": ["answers"],
}
SYSTEM = """Use only the hypothetical bank's message and the explicit public parameter bounds. Do not infer a conventional central-bank rule from outside knowledge. Compare the rates in states A and B. Return undetermined if the information permits more than one direction (including equality); do not guess unspecified parameters. The bank uses one common rule in A and B. Each question is independent. Return every question ID once."""


def classify(v):
    if v > 1e-9:
        return "A_higher"
    if v < -1e-9:
        return "B_higher"
    return "equal"


def gold(q, rho, k, b, delta, missing=False, no_message=False):
    # State variables use common percentage-point units; M is previous memory.
    A, B = q["A"], q["B"]

    def diff(d):
        return (
            rho * (A["previous_rate"] - B["previous_rate"])
            + k
            * (
                A["inflation_gap"]
                - B["inflation_gap"]
                + d * (A["previous_memory"] - B["previous_memory"])
            )
            + b * (A["output_gap"] - B["output_gap"])
        )

    if no_message:
        return "undetermined"
    vals = {classify(diff(d)) for d in ([0, 1] if missing else [delta])}
    return next(iter(vals)) if len(vals) == 1 else "undetermined"


def generate(split: str, *, rng: np.random.Generator | None = None) -> list[dict]:
    """Generate the frozen interpretation benchmark.

    Parameters
    ----------
    split : str
        Development or confirmation coefficient set.
    rng : numpy.random.Generator, optional
        Caller-owned stream. Defaults retain the published seeds 1209/1210.

    Returns
    -------
    list of dict
        Messages, state pairs and exact reference answers.
    """
    if rng is None:
        rng = np.random.default_rng(1209 if split == "development" else 1210)
    settings = (
        [(0.5, 0.4, 0.2, 0.5), (0.8, 0.3, 0.1, 0.8), (0.9, 0.6, 0.3, 0.9), (0.2, 0.8, 0.4, 0.6)]
        if split == "development"
        else [
            (0.6, 0.5, 0.3, 0.7),
            (0.7, 0.2, 0.4, 0.95),
            (0.3, 0.7, 0.2, 0.4),
            (0.95, 0.4, 0.1, 0.85),
        ]
    )
    records = []
    for si, (rho, k, b, d) in enumerate(settings):
        base = "The fictional bank Aster uses a linear rule with coefficients constant across states. Public bounds: the fraction of old memory retained is between 0 and 1 inclusive. All rates, inflation gaps, output gaps and memory values use consistent percentage-point units. Inflation gap means inflation minus target."
        technical = f"Let M be previous memory, p current inflation gap, x current output gap, and r the previous rate. Set m = {d} M + p and i = {rho} r + {k} m + {b} x."
        plain = f"Take {d} times the previous memory and add the current inflation gap. This is the new memory. The rate equals {rho} times the previous rate, plus {k} times the new memory, plus {b} times the current output gap."
        missing = f"Take an unspecified fraction between 0 and 1 of the previous memory and add the current inflation gap. This is the new memory. The rate equals {rho} times the previous rate, plus {k} times the new memory, plus {b} times the current output gap. The fraction is fixed across states but is not disclosed."
        example = f" For example, previous memory 2 and current inflation gap -1 give new memory {2 * d - 1:g}; if the previous rate and output gap are zero, the rate is {k * (2 * d - 1):g}."
        qs = []
        # Equal, pure history, competing current/history, mixed and near-boundary cases.
        for j in range(12):
            A = dict(
                previous_rate=float(rng.integers(-2, 3)),
                inflation_gap=float(rng.integers(-2, 3)),
                output_gap=float(rng.integers(-2, 3)),
                previous_memory=float(rng.integers(-4, 5)),
            )
            B = dict(
                previous_rate=float(rng.integers(-2, 3)),
                inflation_gap=float(rng.integers(-2, 3)),
                output_gap=float(rng.integers(-2, 3)),
                previous_memory=float(rng.integers(-4, 5)),
            )
            if j == 0:
                B = A.copy()
            if j in [1, 2]:
                B = A.copy()
                B["previous_memory"] += -3 if j == 1 else 3
            if j in [3, 4, 5]:
                A = dict(
                    previous_rate=0.0,
                    inflation_gap=-float(j - 2),
                    output_gap=0.0,
                    previous_memory=4.0,
                )
                B = dict(previous_rate=0.0, inflation_gap=0.0, output_gap=0.0, previous_memory=0.0)
            qs.append({"id": j, "A": A, "B": B})
        for variant, txt in [
            ("technical", technical),
            ("plain", plain),
            ("worked_example", plain + example),
            ("missing_duration", missing),
            ("no_message", "No description of the policy rule is provided."),
        ]:
            golds = [
                gold(q, rho, k, b, d, variant == "missing_duration", variant == "no_message")
                for q in qs
            ]
            if variant == "no_message":
                golds[0] = "equal"  # identical inputs under one common deterministic rule
            records.append(
                dict(
                    id=f"{split}_{si}_{variant}",
                    split=split,
                    setting=si,
                    variant=variant,
                    message=base + " " + txt,
                    questions=qs,
                    gold=golds,
                    parameters=dict(rho=rho, k=k, b=b, delta=d),
                )
            )
    return records


def run(records, models):
    clients = {m: Client(MODELS[m], budget=12, cache_dir=DATA / "cache") for m in models}

    def one(rec, m):
        user = rec["message"] + "\nCompare rates for each pair:\n" + json.dumps(rec["questions"])
        body = request_body(MODELS[m], SYSTEM, user, SCHEMA, "policy_comparisons")
        raw = clients[m].complete(body, meta={"case_id": rec["id"]})
        try:
            ans = json.loads(raw["content"])["answers"]
            pred = {a["id"]: a["answer"] for a in ans}
            if len(ans) != len(pred):
                pred = {}
        except (TypeError, ValueError, KeyError):
            pred = {}
        return [
            dict(
                case_id=rec["id"],
                split=rec["split"],
                setting=rec["setting"],
                variant=rec["variant"],
                model=m,
                question=q["id"],
                gold=g,
                predicted=pred.get(q["id"], "invalid"),
                correct=pred.get(q["id"]) == g,
                request_hash=raw["key"],
            )
            for q, g in zip(rec["questions"], rec["gold"], strict=True)
        ]

    rows = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        fs = [ex.submit(one, r, m) for r in records for m in models]
        for f in as_completed(fs):
            rows.extend(f.result())
    return pd.DataFrame(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--split", default="development")
    p.add_argument("--models", nargs="+", default=["gpt54", "gemini38f"])
    args = p.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    seed = 1209 if args.split == "development" else 1210
    records = generate(args.split, rng=np.random.default_rng(seed))
    path = DATA / f"{args.split}_cases.json"
    serialized = json.dumps(records, indent=2)
    if path.exists() and path.read_text() != serialized:
        raise RuntimeError("Frozen cases changed")
    path.write_text(serialized)
    df = run(records, args.models)
    df.to_csv(OUT / f"{args.split}_scores.csv", index=False)
    summary = df.groupby(["model", "variant"]).correct.agg(["mean", "sum", "count"])
    summary.to_csv(OUT / f"{args.split}_summary.csv")
    print(summary.to_string())
    (OUT / f"{args.split}_manifest.json").write_text(
        json.dumps(
            {"case_sha256": sha(serialized), "models": args.models, "system": SYSTEM, "seed": seed}, indent=2
        )
    )


if __name__ == "__main__":
    main()
