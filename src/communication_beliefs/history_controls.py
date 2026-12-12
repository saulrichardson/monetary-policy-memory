"""Minimal-pair controls for historical target/action distinctions."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .history_corpus import BASE, OUT
from .history_measure import SCHEMA, SYSTEM
from .interpretation import Client
from .labels import MODELS, request_body


def cases():
    return [
        (
            "money_target",
            "For the coming year the Committee sets a target range of 4 to 7 percent growth in M2.",
            "quantified_objective",
            True,
        ),
        (
            "money_observation",
            "M2 grew 4 to 7 percent during the past year.",
            "quantified_objective",
            False,
        ),
        (
            "inflation_goal",
            "The Committee seeks inflation of 2 percent over the longer run.",
            "quantified_objective",
            True,
        ),
        (
            "inflation_forecast",
            "The staff forecasts inflation of 2 percent next year.",
            "quantified_objective",
            False,
        ),
        (
            "current_rate",
            "The Committee today sets the policy rate at 4 percent.",
            "quantified_objective",
            False,
        ),
        (
            "monitor_only",
            "The Committee will monitor incoming data and consider a wide range of indicators.",
            "state_contingent_action",
            False,
        ),
        (
            "generic_adjust",
            "Policy may be adjusted as new information arrives.",
            "state_contingent_action",
            False,
        ),
        (
            "directional",
            "If inflation accelerates, the Committee will raise its policy rate.",
            "state_contingent_action",
            True,
        ),
        (
            "threshold",
            "The rate will remain zero at least as long as unemployment exceeds 6.5 percent.",
            "numerical_action_threshold",
            True,
        ),
        (
            "target_not_threshold",
            "The long-run inflation goal is 2 percent.",
            "numerical_action_threshold",
            False,
        ),
        (
            "threshold_not_formula",
            "The rate will remain zero at least as long as unemployment exceeds 6.5 percent.",
            "fully_numerical_rule",
            False,
        ),
        (
            "numeric_rule",
            "In every state, set the annual policy rate to 2 plus 1.5 times the annual inflation gap plus 0.5 times the current output gap, with all gaps in percentage points.",
            "fully_numerical_rule",
            True,
        ),
        (
            "makeup",
            "After sustained inflation shortfalls, we will aim for inflation above target to compensate for those past shortfalls.",
            "past_miss_compensation",
            True,
        ),
        (
            "history_not_makeup",
            "Inflation has been low for several years, and we aim for inflation to return to target.",
            "past_miss_compensation",
            False,
        ),
        (
            "target_period",
            "The Committee targets M2 growth of 4 to 7 percent over the coming calendar year.",
            "calendar_guidance",
            False,
        ),
        (
            "rate_calendar",
            "We expect to keep the policy rate at zero through December next year.",
            "calendar_guidance",
            True,
        ),
    ]


def main():
    models = ["gpt54", "gemini38f"]
    clients = {m: Client(MODELS[m], budget=4, cache_dir=BASE / "controls_cache") for m in models}

    def one(item):
        case, m = item
        id, text, feature, truth = case
        raw = clients[m].complete(
            request_body(MODELS[m], SYSTEM, text, SCHEMA, "historical_policy_content"),
            meta={"control": id},
        )
        got = json.loads(raw["content"])
        return dict(
            id=id,
            model=m,
            text=text,
            feature=feature,
            gold=truth,
            predicted=got[feature]["present"],
            correct=truth == got[feature]["present"],
            evidence=got[feature]["evidence"],
            request_hash=raw["key"],
        )

    with ThreadPoolExecutor(max_workers=4) as ex:
        df = pd.DataFrame(ex.map(one, [(r, m) for r in cases() for m in models]))
    df.to_csv(OUT / "controls.csv", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
