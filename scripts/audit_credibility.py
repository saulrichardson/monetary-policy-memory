"""Independent economic/branch audit of the policy-abandonment extension.

This script builds private equations from calibration, reconstructs the reset
and policy-state law without descriptor matrices, and solves selected fallback
branches using a separate scalar-equation boundary-value implementation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

from eolie.credibility import CredibilityEngine, expected_path, metrics
from eolie.shadow_floor import FloorEngine


def private_coefficients(p):
    """Recompute private coefficients from primitive calibration independently."""
    labor = 1 / (1 + p.gamma * (1 - p.gov_share) * (1 + p.markup))
    eta = labor / (1 - labor)
    marginal_cost = 1 / (1 - p.gov_share) + eta
    a = p.sigma / (1 - p.gov_share) - p.gamma * (p.sigma - 1) * eta
    yz = (1 + eta) / marginal_cost
    yg = p.gov_share / (1 - p.gov_share) / marginal_cost
    return {
        "a": a,
        "kappa": (1 - p.calvo) * (1 - p.beta * p.calvo) / p.calvo * marginal_cost,
        "markup": (1 - p.calvo)
        * (1 - p.calvo * p.beta * p.rho_m)
        / p.calvo
        * p.markup
        / (1 + p.markup),
        "rz": (-p.gamma * (p.sigma - 1) * eta - a * yz) * (1 - p.rho_z),
        "rg": (p.sigma * p.gov_share / (1 - p.gov_share) - a * yg) * (1 - p.rho_g),
    }


def policy_feedback(policy, state, y):
    """Feedback using state [physical shocks, inherited rate, memory..., natural]."""
    pi, x, _ = y
    if policy["kind"] == "current":
        average = pi
    elif policy["kind"] == "rolling":
        average = (pi + state[4:-1].sum()) / policy["window"]
    elif policy["kind"] == "geometric":
        average = (1 - policy["decay"]) * pi + policy["decay"] * state[4]
    else:
        average = pi + policy["decay"] * state[4]
    return policy["rho"] * state[3] + policy["k_pi"] * average + policy["k_x"] * x


def state_law(policy, state, y, inheritance, params, persistence):
    """Reconstruct transitions from economics, without engine.n or engine.reset."""
    next_state = np.zeros_like(state)
    next_state[:3] = state[:3] * [params.rho_z, params.rho_g, params.rho_m]
    next_state[3] = y[2] if inheritance == "actual" else policy_feedback(policy, state, y)
    if policy["kind"] == "rolling" and policy["window"] > 1:
        next_state[4] = y[0]
        next_state[5:-1] = state[4:-2]
    elif policy["kind"] == "geometric":
        next_state[4] = (1 - policy["decay"]) * y[0] + policy["decay"] * state[4]
    elif policy["kind"] == "accumulator":
        next_state[4] = y[0] + policy["decay"] * state[4]
    next_state[-1] = persistence * state[-1]
    return next_state


def reset_law(state, y, params, persistence):
    """Fallback has three physical shocks, actual inherited rate, and natural rate."""
    return np.r_[
        state[:3] * [params.rho_z, params.rho_g, params.rho_m], y[2], persistence * state[-1]
    ]


def residual(c, p, state, current, future):
    pi, x, rate = current
    pi_next, x_next, _ = future
    return np.array(
        [
            c["a"] * (x - x_next)
            + rate
            - pi_next
            - c["rz"] * state[0]
            - c["rg"] * state[1]
            - state[-1],
            pi - p.beta * pi_next - c["kappa"] * x - c["markup"] * state[2],
        ]
    )


def direct_fallback(initial, policy, params, persistence, floor, horizon=640):
    """Separate scalar-equation solve; zero terminal jumps far after scoring.

    Variables at each date are output, inflation, and actual rate. Physical
    disturbances are known AR paths. The terminal condition is deliberately
    independent of the engine's QZ graph, with a long-horizon check.
    """
    c = private_coefficients(params)
    n = 3 * horizon
    base = lil_matrix((n, n))
    rhs = np.zeros(n)
    disturbances = (
        initial[[0, 1, 2, 4]][None, :]
        * np.array([params.rho_z, params.rho_g, params.rho_m, persistence])[None, :]
        ** np.arange(horizon)[:, None]
    )
    for t in range(horizon):
        j = 3 * t
        base[j, j], base[j, j + 2] = c["a"], 1
        base[j + 1, j], base[j + 1, j + 1] = -c["kappa"], 1
        if t + 1 < horizon:
            base[j, j + 3], base[j, j + 4] = -c["a"], -1
            base[j + 1, j + 4] = -params.beta
        rhs[j] = c["rz"] * disturbances[t, 0] + c["rg"] * disturbances[t, 1] + disturbances[t, 3]
        rhs[j + 1] = c["markup"] * disturbances[t, 2]
        base[j + 2, j : j + 3] = [-policy["k_x"], -policy["k_pi"], 1]
        if t:
            base[j + 2, j - 1] = -policy["rho"]
        else:
            rhs[j + 2] = policy["rho"] * initial[3]
    active = np.zeros(horizon, dtype=bool)
    for iteration in range(150):
        matrix, target = base.copy(), rhs.copy()
        for t in np.flatnonzero(active):
            j = 3 * int(t) + 2
            matrix.rows[j], matrix.data[j], target[j] = [j], [1.0], floor
        path = spsolve(matrix.tocsc(), target).reshape(horizon, 3)
        desired = policy["rho"] * np.r_[initial[3], path[:-1, 2]]
        desired += policy["k_pi"] * path[:, 1] + policy["k_x"] * path[:, 0]
        updated = desired < floor - 1e-10
        if np.array_equal(updated, active):
            return path[:, [1, 0, 2]], iteration + 1
        active = updated
    raise RuntimeError("Independent fallback did not converge")


def audit_case(engine, path):
    """Audit direct equations, branch weights, and hazard-consistent terminal graph."""
    assert path.status == "converged", path.status
    c, p = private_coefficients(engine.params), engine.params
    errors, reset_errors, law_errors = [], [], []
    for t in range(engine.horizon - 1):
        future = (1 - path.hazard) * path.outcomes[t + 1] + path.hazard * path.branches[t, 0]
        errors.extend(residual(c, p, path.states[t], path.outcomes[t], future))
        reset_errors.extend(
            path.branch_states[t, 0]
            - reset_law(path.states[t], path.outcomes[t], p, engine.s.persistence)
        )
        law_errors.extend(
            path.states[t + 1]
            - state_law(
                engine.policy,
                path.states[t],
                path.outcomes[t],
                path.inheritance,
                p,
                engine.s.persistence,
            )
        )
    graph_errors = []
    for state in np.eye(engine.s.ns):
        y = (engine.f @ state)[[1, 0, 2]]
        nxt = state_law(engine.policy, state, y, path.inheritance, p, engine.s.persistence)
        after_survival = (engine.f @ nxt)[[1, 0, 2]]
        reset = reset_law(state, y, p, engine.s.persistence)
        after_switch = (engine.b.f @ reset)[[1, 0, 2]]
        future = (1 - path.hazard) * after_survival + path.hazard * after_switch
        graph_errors.extend(residual(c, p, state, y, future))
        graph_errors.append(y[2] - policy_feedback(engine.policy, state, y))
    q = 80
    realization_values, weights = [], []
    for switch in range(1, q):
        realization_values.append(
            np.vstack([path.outcomes[:switch], path.branches[switch - 1, : q - switch]])
        )
        weights.append(path.hazard * (1 - path.hazard) ** (switch - 1))
    realization_values.append(path.outcomes[:q])
    weights.append((1 - path.hazard) ** (q - 1))
    tree = np.asarray(realization_values) * [400, 100, 400]
    probability = np.asarray(weights)
    loss = tree**2 @ [1, 1, 0.02]
    expected_loss = probability @ loss.sum(axis=1)
    mean = np.einsum("s,stj->tj", probability, tree)
    loss_of_mean = np.sum(mean**2 @ [1, 1, 0.02])
    report = {
        "kind": engine.policy["kind"],
        "inheritance": path.inheritance,
        "hazard": path.hazard,
        "horizon": engine.horizon,
        "private_equation_error": float(np.max(np.abs(errors))),
        "reset_error": float(np.max(np.abs(reset_errors))),
        "state_law_error": float(np.max(np.abs(law_errors))),
        "hazard_graph_error": float(np.max(np.abs(graph_errors))),
        "probability_sum_error": float(abs(probability.sum() - 1)),
        "expected_loss": float(expected_loss),
        "expected_loss_error": float(abs(expected_loss - metrics(path)["expected_loss"])),
        "mean_path_error_pp": float(np.max(abs(mean - expected_path(path) * [400, 100, 400]))),
        "loss_of_mean": float(loss_of_mean),
        "jensen_gap": float(expected_loss - loss_of_mean),
    }
    for key, value in report.items():
        if key.endswith("error") or key.endswith("error_pp"):
            assert value < 2e-9, (key, value)
    assert report["jensen_gap"] > -1e-9
    return report


def run(root):
    source = root / "results/eolie_memory_design_selected.json"
    choices = json.loads(source.read_text())["practical_selected"]
    keys = ("kind", "rho", "k_pi", "k_x", "window", "decay")
    policies = {q["kind"]: {k: q[k] for k in keys} for q in choices}
    current, fading = policies["current"], policies["geometric"]
    report = {"cases": [], "independent_fallback": []}
    selected = [
        (fading, "shadow", 0.05),
        (fading, "actual", 0.2),
        (current, "actual", 0.2),
        (fading, "shadow", 0.0),
        (fading, "shadow", 1.0),
    ]
    for policy, inheritance, hazard in selected:
        engine = CredibilityEngine(
            policy, current, inheritance=inheritance, hazard=hazard, horizon=80
        )
        path = engine.solve()
        result = audit_case(engine, path)
        if hazard == 0 or (policy == current and inheritance == "actual") or hazard == 1:
            compare_policy = policy if hazard == 0 else current
            compare_inheritance = inheritance if hazard == 0 else "actual"
            baseline = FloorEngine(compare_policy, 0.95, compare_inheritance, horizon=80).solve(8)
            difference = float(
                np.max(abs(expected_path(path) - baseline.outcomes) * [400, 100, 400])
            )
            result["limiting_case_error_pp"] = difference
            assert difference < 2e-9
        if inheritance == "shadow" and hazard == 0.05:
            for index in (0, 3, 10, 30):
                initial = reset_law(path.states[index], path.outcomes[index], engine.params, 0.95)
                independent, iterations = direct_fallback(
                    initial, current, engine.params, 0.95, engine.floor
                )
                difference = float(
                    np.max(abs(independent[:80] - path.branches[index, :80]) * [400, 100, 400])
                )
                assert difference < 1e-7, difference
                report["independent_fallback"].append(
                    {
                        "abandonment_quarter": index + 1,
                        "direct_solve_horizon": 640,
                        "iterations": iterations,
                        "first80_error_pp": difference,
                        "initial_actual_rate": float(initial[3]),
                        "discarded_notional_rate": float(path.notional_rate[index]),
                    }
                )
            longer = CredibilityEngine(
                policy, current, inheritance=inheritance, hazard=hazard, horizon=160
            ).solve()
            difference = float(np.max(abs(path.outcomes - longer.outcomes[:80]) * [400, 100, 400]))
            result["horizon80_160_difference_pp"] = difference
            assert difference < 2e-9
        report["cases"].append(result)
    report["scope"] = (
        "Independent scalar-equation fallback, direct private equations/reset/graph, probability-weighted losses; five fresh severe-episode cases."
    )
    report["sha256"] = {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
        for name in (
            "src/eolie/credibility.py",
            "scripts/audit_credibility.py",
            "results/eolie_memory_design_selected.json",
        )
    }
    report["status"] = "passed"
    (root / "results/eolie_credibility_independent_audit.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(run(args.root.resolve()), indent=2))
