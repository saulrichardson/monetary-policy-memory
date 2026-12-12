"""Profile the current equilibrium workload after imports and data loading."""

from __future__ import annotations

import cProfile
import io
import json
import pstats
import time
from pathlib import Path

import pandas as pd

from communication_beliefs.model import Beliefs, Rule, solve
from eolie.model import moments

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Write CPU/wall timings and function costs for all 403 feasible designs."""
    jobs = []
    for gain in (.08, .25):
        grid = pd.read_csv(ROOT / f"results/communication/e6_belief_surface_gain{gain}.csv")
        for row in grid.itertuples():
            if row.feasible:
                rule = Rule(row.kind, row.rho, row.k_pi, row.k_x,
                            decay=0 if pd.isna(row.decay) else row.decay)
                jobs.append((Beliefs(row.lam, row.lam_i, gain), rule))
    profile = cProfile.Profile()
    cpu, wall = time.process_time(), time.perf_counter()
    profile.enable()
    for beliefs, rule in jobs:
        moments(solve(beliefs, rule))
    profile.disable()
    elapsed_cpu, elapsed_wall = time.process_time() - cpu, time.perf_counter() - wall
    output = ROOT / "results/communication/release"
    output.mkdir(parents=True, exist_ok=True)
    report = io.StringIO()
    pstats.Stats(profile, stream=report).strip_dirs().sort_stats("cumulative").print_stats(20)
    (output / "model_profile.txt").write_text(report.getvalue().rstrip() + "\n")
    metadata = {"policies": len(jobs), "cpu_seconds": elapsed_cpu,
                "wall_seconds": elapsed_wall, "cpu_to_wall": elapsed_cpu / elapsed_wall,
                "scope": "warm imports; preloaded policies; solve and moments",
                "bottleneck": "equilibrium linear algebra (QZ and Lyapunov)",
                "workload": "CPU-bound; no network or disk access inside timed region"}
    (output / "model_profile.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
