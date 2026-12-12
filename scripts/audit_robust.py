"""Independently audit the final robust-policy selection and stored moments.

Run after the polished robustness menu has been generated:
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python scripts/audit_robust.py

The audit reconstructs feasibility, scenario oracles, and the nominal/minimax
choices directly from the saved arrays. It does not call the tuning module's
selection helpers. A deterministic sample is also solved directly through the
independent impact-rule descriptor, including the exact increment endpoint.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from eolie.mechanism import solve_impact_descriptor  # noqa: E402
from eolie.model import Params, moments, solve  # noqa: E402

SEED = 20261201
RANDOM_POLICIES = 15
CAP_TOLERANCE = 1e-8
VALUE_TOLERANCE = 1e-8


def require(condition: bool, message: str) -> None:
    """Fail the audit explicitly, including when Python assertions are disabled."""
    if not condition:
        raise ValueError(message)


def audit(root: Path) -> dict[str, Any]:
    """Reconstruct final selections, audit deterministic spot checks, and save evidence."""
    summary_path = root / "results/eolie_tuned_robust_polished.json"
    arrays_path = root / "results/eolie_tuned_robust_polished_arrays.npz"
    summary = json.loads(summary_path.read_text())
    with np.load(arrays_path, allow_pickle=False) as arrays:
        losses = arrays["loss"]
        rate_sd = arrays["rate_sd"]
        kinds = arrays["kind"]
        policies = arrays["policy"]
        alphas = arrays["calvo"]

    count = len(policies)
    require(policies.shape == (count, 3), "Expected policy columns rho, k_pi, k_x")
    require(losses.shape == rate_sd.shape == (count, len(alphas)), "Moment-array shape mismatch")
    require(kinds.shape == (count,), "Policy-family array shape mismatch")
    require(bool(np.all(np.isfinite(policies))), "Nonfinite policy coefficients")
    require(bool(np.all(np.isfinite(alphas))), "Nonfinite structural scenarios")
    central_matches = np.flatnonzero(np.isclose(alphas, Params().calvo, atol=1e-12, rtol=0))
    require(len(central_matches) == 1, "Central calibration must appear exactly once")
    central_column = int(central_matches[0])

    cap = float(summary["rate_sd_cap"])
    source_cap = moments(solve())["rate_sd"]
    require(abs(cap - source_cap) < VALUE_TOLERANCE, "The common cap differs from source reference")
    feasible = np.isfinite(losses) & np.isfinite(rate_sd) & (rate_sd <= cap + CAP_TOLERANCE)
    all_feasible = feasible.all(axis=1)
    require(bool(all_feasible.any()), "No policy satisfies every scenario's rate cap")
    oracle = np.min(np.where(feasible, losses, np.inf), axis=0)
    require(bool(np.all(np.isfinite(oracle) & (oracle > 0))), "Invalid scenario oracle")
    excess = losses / oracle - 1
    robust = int(np.argmin(np.where(all_feasible, excess.max(axis=1), np.inf)))
    nominal = int(
        np.argmin(np.where(feasible[:, central_column], losses[:, central_column], np.inf))
    )
    reported = {row["selection"]: row for row in summary["selected"]}
    require(nominal == reported["nominal"]["policy_id"], "Nominal selected index disagrees")
    require(robust == reported["minimax_regret"]["policy_id"], "Robust selected index disagrees")
    require(count == summary["menu_count"], "Candidate count disagrees")
    require(
        int(all_feasible.sum()) == summary["all_scenario_feasible_count"],
        "All-scenario feasible count disagrees",
    )
    oracle_error = float(np.max(abs(oracle - np.asarray(summary["oracle_losses"]))))
    require(oracle_error < VALUE_TOLERANCE, "Scenario oracle values disagree")

    random_ids = np.random.default_rng(SEED).choice(count, RANDOM_POLICIES, replace=False)
    # Preserve the original audit's sample and ordering exactly.
    checked_ids = [nominal, robust, *map(int, random_ids)]
    moment_error = 0.0
    invalid_reproduced = 0
    valid_checked = 0
    for idx in checked_ids:
        for j, alpha in enumerate(alphas):
            params = replace(Params(), calvo=float(alpha))
            try:
                solution = solve_impact_descriptor(
                    str(kinds[idx]),
                    float(policies[idx, 0]),
                    float(policies[idx, 1]),
                    float(policies[idx, 2]),
                    params=params,
                )
            except (ValueError, np.linalg.LinAlgError):
                require(
                    bool(np.isinf(losses[idx, j]) and np.isinf(rate_sd[idx, j])),
                    f"Direct solution failed for stored finite case {idx}, scenario {j}",
                )
                invalid_reproduced += 1
                continue
            values = moments(solution)
            require(
                bool(np.isfinite(losses[idx, j]) and np.isfinite(rate_sd[idx, j])),
                f"Stored invalid case {idx}, scenario {j} has a direct valid solution",
            )
            require(
                solution.residual < 1e-10, "Direct descriptor equilibrium residual is excessive"
            )
            difference = max(
                abs(values["loss"] - losses[idx, j]),
                abs(values["rate_sd"] - rate_sd[idx, j]),
            )
            moment_error = max(moment_error, float(difference))
            valid_checked += 1
    require(moment_error < VALUE_TOLERANCE, "Stored moments fail direct-solution spot checks")

    continuous_oracles = np.array(
        [
            min(row["loss"] for row in summary["continuous_oracles"] if row["calvo"] == alpha)
            for alpha in alphas
        ]
    )
    added_improvement = float(np.max(continuous_oracles - oracle))
    require(
        abs(added_improvement - summary["oracle_improvement_after_adding_robust_candidates"])
        < VALUE_TOLERANCE,
        "Candidate augmentation changed oracle quality inconsistently with the summary",
    )
    require(
        added_improvement < VALUE_TOLERANCE,
        "An augmented-menu candidate materially improves a reported continuous oracle",
    )
    worst_regret = float(100 * excess[robust].max())
    central_cost = float(
        100 * (losses[robust, central_column] / losses[nominal, central_column] - 1)
    )
    require(
        abs(worst_regret - reported["minimax_regret"]["worst_excess_loss_percent"])
        < VALUE_TOLERANCE,
        "Reported worst regret disagrees",
    )
    require(
        abs(central_cost - reported["minimax_regret"]["central_cost_percent"]) < VALUE_TOLERANCE,
        "Reported cost of robustness disagrees",
    )
    review = {
        "passed": True,
        "menu_count": count,
        "all_scenario_feasible": int(all_feasible.sum()),
        "nominal_id": nominal,
        "robust_id": robust,
        "oracle_max_error": oracle_error,
        "direct_moment_spotcheck_max_error": moment_error,
        "invalid_spotchecks_reproduced": invalid_reproduced,
        "robust_policy": {
            "kind": str(kinds[robust]),
            "rho": float(policies[robust, 0]),
            "k_pi": float(policies[robust, 1]),
            "k_x": float(policies[robust, 2]),
        },
        "robust_max_rate_sd": float(rate_sd[robust].max()),
        "worst_regret_percent": worst_regret,
        "central_cost_percent": central_cost,
        "refined_added_candidates_better_than_oracles": added_improvement,
        "spotcheck_seed": SEED,
        "random_policies_checked": RANDOM_POLICIES,
        "checked_policy_ids": checked_ids,
        "valid_policy_scenario_checks": valid_checked,
        "total_policy_scenario_checks": valid_checked + invalid_reproduced,
        "cap_feasibility_tolerance": CAP_TOLERANCE,
        "numerical_value_tolerance": VALUE_TOLERANCE,
        "input_sha256": {
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [summary_path, arrays_path]
        },
        "audit_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    output_path = root / "results/eolie_mechanism_robust_review.json"
    output_path.write_text(json.dumps(review, indent=2, allow_nan=False) + "\n")
    return review


def main() -> None:
    """Run the independent audit against the supplied project directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT)
    args = parser.parse_args()
    report = audit(args.root.resolve())
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "passed",
                    "menu_count",
                    "all_scenario_feasible",
                    "total_policy_scenario_checks",
                    "direct_moment_spotcheck_max_error",
                    "worst_regret_percent",
                    "central_cost_percent",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
