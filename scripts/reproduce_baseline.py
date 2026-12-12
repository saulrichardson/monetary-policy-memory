"""Run the complete scientific investigation using frozen input snapshots."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Execute ordered checks and outputs, recording timing and content hashes."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checks", action="store_true")
    parser.add_argument("--papers", action="store_true")
    args = parser.parse_args()
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1",
               VECLIB_MAXIMUM_THREADS="1", MPLBACKEND="Agg")
    commands = [
        [sys.executable, "docs/source_math_checks.py"],
        [sys.executable, "-m", "eolie.run", "--root", str(ROOT)],
        [sys.executable, "-m", "eolie_validation", "--root", str(ROOT)],
        [sys.executable, "-m", "eolie.tuning", "--root", str(ROOT)],
        [sys.executable, "-m", "eolie.mechanism", "--root", str(ROOT), "--sensitivity"],
        [sys.executable, "-m", "eolie.tuning", "--root", str(ROOT), "--robust-only"],
        [sys.executable, "scripts/audit_robust.py"],
        [sys.executable, "-m", "eolie.floor", "--root", str(ROOT)],
        [sys.executable, "-m", "eolie.mechanism", "--root", str(ROOT), "--audit-floor"],
        [sys.executable, "-m", "eolie.history", "--root", str(ROOT)],
        [sys.executable, "-m", "eolie.floor_validation", "--root", str(ROOT)],
        [sys.executable, "scripts/audit_floor_validation.py"],
        [sys.executable, "-m", "eolie.memory_design", "--root", str(ROOT)],
        [sys.executable, "-m", "eolie.shock_mix", "--root", str(ROOT), "--with-policy"],
        [sys.executable, "-m", "eolie.shadow_floor", "--root", str(ROOT)],
        [sys.executable, "-m", "eolie.shadow_floor", "--root", str(ROOT),
         "--policies", "results/eolie_memory_design_selected.json",
         "--selection", "practical_selected", "--suffix", "practical"],
        [sys.executable, "-m", "eolie.shadow_floor", "--root", str(ROOT),
         "--policies", "results/eolie_memory_design_selected.json",
         "--suffix", "long_memory", "--representatives-only"],
        [sys.executable, "-m", "eolie.contribution", "--root", str(ROOT)],
        [sys.executable, "-m", "eolie.credibility", "--root", str(ROOT)],
        [sys.executable, "scripts/audit_credibility.py"],
        [sys.executable, "-m", "eolie.objective_sensitivity", "--root", str(ROOT)],
        [sys.executable, "scripts/audit_objectives.py"],
        [sys.executable, "-m", "eolie.forecast_diagnosis", "--root", str(ROOT)],
        [sys.executable, "scripts/audit_forecast_diagnosis.py"],
        [sys.executable, "scripts/paper_tables.py"],
        [sys.executable, "scripts/extension_tables.py"],
        [sys.executable, "scripts/floor_validation_tables.py"],
        [sys.executable, "scripts/revision_tables.py"],
        [sys.executable, "scripts/critique_tables.py"],
    ]
    if args.checks:
        commands += [
            [
                sys.executable,
                "-m",
                "ruff",
                "check",
                "src/eolie",
                "src/eolie_validation.py",
                "tests",
                "scripts",
            ],
            [sys.executable, "-m", "ty", "check"],
            [sys.executable, "-m", "pytest", "-q"],
            [
                sys.executable,
                "-m",
                "pdoc",
                "eolie",
                "eolie_validation",
                "-o",
                "build/docs",
                "--docformat",
                "numpy",
            ],
        ]
    if args.papers:
        commands.append([sys.executable, "scripts/build_paper.py"])
    timings = []
    for command in commands:
        print("Running:", " ".join(command[1:]), flush=True)
        start = time.perf_counter()
        subprocess.run(command, cwd=ROOT, env=env, check=True)
        timings.append({"command": command[1:], "seconds": time.perf_counter() - start})
    paths = list((ROOT / "src/eolie").glob("*.py"))
    paths += [ROOT / "src/eolie_validation.py", ROOT / "uv.lock"]
    paths += list((ROOT / "scripts").glob("*.py"))
    paths += list((ROOT / "tests").glob("test_eolie*.py"))
    paths += list((ROOT / "data/eolie_validation").glob("*.csv"))
    manifest = {
        "python": sys.version,
        "platform": platform.platform(),
        "threading": {k: env[k] for k in ["OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"]},
        "timings": timings,
        "sha256": {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths
        },
        "status": "All selected stages completed successfully.",
    }
    (ROOT / "results/eolie_reproduction_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    print("Reproduction complete; see results/eolie_reproduction_manifest.json")


if __name__ == "__main__":
    main()
