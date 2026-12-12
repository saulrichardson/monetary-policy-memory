"""Offline verification and publication build for the communication-memory project."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--papers", action="store_true", help="also compile paper/paper.pdf"
    )
    p.add_argument(
        "--retune-belief-grid",
        action="store_true",
        help="expensive multistart reoptimization of the two main belief grids",
    )
    p.add_argument(
        "--structural-uncertainty",
        action="store_true",
        help="rerun the 600-draw structural-uncertainty experiment (about ten minutes on six cores)",
    )
    p.add_argument(
        "--skip-checks",
        action="store_true",
        help="skip pytest/lint/types; scientific replay still runs",
    )
    p.add_argument("--full", action="store_true", help="retune both grids and rerun structural uncertainty")
    p.add_argument("--surveys", action="store_true", help="require the two local survey inputs")
    args = p.parse_args()
    args.retune_belief_grid |= args.full
    args.structural_uncertainty |= args.full
    survey_files = ["data/communication/surveys/MICH.csv", "data/communication/surveys/spf_median_cpi_level.csv"]
    if args.surveys and not all((ROOT / f).is_file() for f in survey_files):
        p.error("Survey inputs missing. See REPRODUCING.md for acquisition steps.")
    if not args.surveys:
        print("Survey results read from archived summary. Use --surveys for raw-data replication.")
    out = ROOT / "results/communication/release"
    out.mkdir(parents=True, exist_ok=True)
    env = {
        **os.environ,
        "COMMUNICATION_OFFLINE": "1",
        "MPLBACKEND": "Agg",
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
    }
    commands = []
    if args.retune_belief_grid:
        commands.append(
            ("retune_belief_grid", [sys.executable, "-m", "communication_beliefs.bounds"])
        )
    if not args.skip_checks:
        commands.extend(
            [
                ("tests", [sys.executable, "-m", "pytest", "-q"]),
                ("lint", [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"]),
                ("types", [sys.executable, "-m", "ty", "check"]),
            ]
        )
    commands.extend(
        [
            (
                "policy_audit",
                [
                    sys.executable,
                    "-m",
                    "cProfile",
                    "-o",
                    str(out / "audit_profile.pstats"),
                    "scripts/audit_communication_release.py",
                ],
            ),
            ("model_profile", [sys.executable, "scripts/profile_communication.py"]),
            ("interpretation_replay", [sys.executable, "scripts/reproduce_interpretation.py"]),
            ("history_replay", [sys.executable, "scripts/reproduce_history.py"]),
            (
                "market_validation",
                [sys.executable, "-m", "communication_beliefs.text_validation", "--skip-api"],
            ),
            ("grid_summaries", [sys.executable, "-m", "communication_beliefs.bounds", "summarize"]),
        ]
    )
    if args.structural_uncertainty:
        commands.append(
            ("structural_uncertainty", [sys.executable, "scripts/communication_structural_uncertainty.py"])
        )
    for script in [
        "communication_impulse_example",
        "communication_impulse_figure",
        "communication_understanding_check",
        "communication_heldout_validation",
        *(["communication_survey_validation"] if args.surveys else []),
        "communication_range_sensitivity",
        "communication_e6_figure",
        "communication_threshold_figure",
        "communication_e7_figure",
        "communication_text_figure",
    ]:
        commands.append((script, [sys.executable, f"scripts/{script}.py"]))
    commands.append(
        (
            "api_docs",
            [
                sys.executable,
                "-m",
                "pdoc",
                "communication_beliefs.model",
                "communication_beliefs.bgr",
                "communication_beliefs.communication_exposure",
                "-o",
                "build/docs/communication",
            ],
        )
    )
    timings = []
    for name, command in commands:
        start = time.perf_counter()
        print("Running", name, flush=True)
        with (out / f"{name}.log").open("w") as log:
            result = subprocess.run(
                command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT
            )
        timings.append(
            {
                "stage": name,
                "seconds": round(time.perf_counter() - start, 3),
                "exit_code": result.returncode,
            }
        )
        if result.returncode:
            print((out / f"{name}.log").read_text()[-4000:])
            raise SystemExit(result.returncode)
    import pstats

    with (out / "performance.txt").open("w") as stream:
        pstats.Stats(str(out / "audit_profile.pstats"), stream=stream).strip_dirs().sort_stats(
            "cumulative"
        ).print_stats(20)
    profile = out / "performance.txt"
    profile.write_text(profile.read_text().replace(str(ROOT), "<project>"))
    if args.papers:
        subprocess.run(
            [sys.executable, "scripts/build_paper.py"], cwd=ROOT, env=env, check=True
        )
    inputs = [
        "uv.lock",
        "data/communication/history/documents.jsonl",
        "data/communication/history/primary_reports.jsonl",
        "results/communication/e6_belief_surface_gain0.08.csv",
        "results/communication/e6_belief_surface_gain0.25.csv",
        "results/communication/structural_uncertainty.csv",
        *(survey_files if args.surveys else ["results/communication/survey_validation.csv"]),
    ]
    manifest = {
        "offline": True,
        "survey_inputs": "raw" if args.surveys else "archived summary",
        "random_seeds": {"interpretation_development": 1209, "interpretation_confirmation": 1210,
                         "sentence_sampling": 20261208, "market_permutation": 20261208,
                         "equation_checks": 0, "market_bootstrap": 20261210,
                         "heldout_bootstrap": 20261210, "survey_bootstrap": 20261210,
                         "structural_uncertainty": 20261210},
        "reoptimized_belief_grid": args.retune_belief_grid,
        "stages": timings,
        "input_sha256": {s: hashlib.sha256((ROOT / s).read_bytes()).hexdigest() for s in inputs},
    }
    (out / "reproduction_manifest.json").write_text(json.dumps(manifest, indent=2))
    print("Final reproduction passed.", flush=True)


if __name__ == "__main__":
    main()
