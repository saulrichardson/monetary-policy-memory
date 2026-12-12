"""Second-stage falsification: natural omissions and equivalent normalized memory.

Designed after development ceiling results; confirmation uses new coefficients.
"""

import json

from .interpretation import DATA, OUT, generate, run


def cases():
    records = []
    for rec in generate("confirmation"):
        if rec["variant"] != "plain":
            continue
        p = rec["parameters"]
        rho, k, b, d = p["rho"], p["k"], p["b"], p["delta"]
        for variant in ["paraphrase", "normalized_average", "implicit_missing"]:
            r = json.loads(json.dumps(rec))
            r["id"] += "_" + variant
            r["variant"] = variant
            base = "This fictional bank uses one fixed rule in both states. Memory retention is in [0,1]. All variables use consistent units. "
            if variant == "paraphrase":
                text = f"The bank carries forward {100 * d:g} percent of last period's inflation memory, then adds today's inflation gap. It multiplies that updated tally by {k}. To that contribution it adds {rho} times the preceding rate and {b} times the output gap."
            elif variant == "implicit_missing":
                text = f"The bank carries forward a fraction of last period's inflation memory, then adds today's inflation gap. It multiplies that updated tally by {k}. To that contribution it adds {rho} times the preceding rate and {b} times the output gap."
                from .interpretation import gold

                r["gold"] = [gold(q, rho, k, b, d, missing=True) for q in r["questions"]]
            else:
                text = f"The variable previous_memory is a normalized average of past inflation gaps. Update that average as {d} times previous_memory plus {1 - d:.12g} times current inflation_gap. Set the rate to {rho} times previous_rate plus {k / (1 - d):.12g} times the updated average plus {b} times output_gap."
                for q in r["questions"]:
                    for side in ["A", "B"]:
                        q[side]["previous_memory"] *= 1 - d
            r["message"] = base + text
            records.append(r)
    return records


if __name__ == "__main__":
    rs = cases()
    (DATA / "challenge_cases.json").write_text(json.dumps(rs, indent=2))
    df = run(rs, ["gpt54", "gemini38f"])
    df.to_csv(OUT / "challenge_scores.csv", index=False)
    print(df.groupby(["model", "variant"]).correct.agg(["mean", "sum", "count"]).to_string())
