"""Offline replay of every selected and rejected experiment; no credentials needed."""

import os

os.environ["COMMUNICATION_OFFLINE"] = "1"
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from communication_beliefs.interpretation import DATA, OUT, generate, run
from communication_beliefs.interpretation_challenge import cases
from communication_beliefs.interpretation_extensions import conditions, extraction
from communication_beliefs.interpretation_real import main as historical

ROOT = Path(__file__).resolve().parents[1]
models = ["gpt54", "gemini38f"]


def check(actual, path, keys):
    expected = pd.read_csv(path)
    cols = expected.columns.tolist()
    pd.testing.assert_frame_equal(
        actual[cols].sort_values(keys).reset_index(drop=True),
        expected.sort_values(keys).reset_index(drop=True),
        check_dtype=False,
    )
    print("Replay matched:", path.name, flush=True)


for split in ["development", "confirmation"]:
    seed = 1209 if split == "development" else 1210
    print(f"Interpretation {split}: seed={seed}", flush=True)
    base = generate(split, rng=np.random.default_rng(seed))
    check(run(base, models), OUT / f"{split}_scores.csv", ["case_id", "model", "question"])
    check(
        run(conditions(split), models),
        OUT / f"{split}_conditions_scores.csv",
        ["case_id", "model", "question"],
    )
    summaries = json.loads((DATA / f"{split}_summaries.json").read_text())
    check(
        run(summaries, models),
        OUT / f"{split}_summaries_scores.csv",
        ["case_id", "model", "question"],
    )
    check(
        extraction(base + summaries, models), OUT / f"{split}_extraction.csv", ["case_id", "model"]
    )
check(run(cases(), models), OUT / "challenge_scores.csv", ["case_id", "model", "question"])
historical()
for command in [
    [sys.executable, "-m", "communication_beliefs.communication_exposure"],
    [sys.executable, "scripts/communication_duration_robustness.py"],
    [sys.executable, "scripts/communication_interpretation_report.py"],
]:
    subprocess.run(command, cwd=ROOT, check=True)
print("All cached experiments and publication artifacts reproduced offline.")
