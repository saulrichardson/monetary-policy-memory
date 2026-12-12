"""Replay historical extraction/analysis without network requests or API charges."""

import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
env = {**os.environ, "COMMUNICATION_OFFLINE": "1"}
commands = [
    ["history_measure", "--sample", "pilot"],
    ["history_measure", "--sample", "all", "--models", "gpt54"],
    ["history_measure", "--sample", "pilot", "--models", "gpt54", "--view", "first1500"],
    ["history_controls"],
    ["history_pairs"],
    ["history_analysis"],
    ["history_targets"],
    ["history_target_analysis"],
]
for module, *args in commands:
    subprocess.run(
        [sys.executable, "-m", "communication_beliefs." + module, *args],
        cwd=root,
        env=env,
        check=True,
    )
