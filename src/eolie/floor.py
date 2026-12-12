"""Perfect-foresight episodes with a lower bound on the actual policy rate.

The private equations remain those of the first-order Eo--Lie economy. A
surprise initial disturbance is followed by its known AR(1) path, and agents
anticipate the full sequence of binding and nonbinding policy regimes. The
unconstrained stable graph supplies the terminal continuation. This is a
piecewise-linear transition experiment, not a stochastic welfare solution.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.sparse import csr_matrix, lil_matrix
from scipy.sparse.linalg import spsolve

from eolie.model import Array, Params, Policy, Solution, matrices, solve

BoolArray = NDArray[np.bool_]


@dataclass
class FloorSolution:
    """Solved episode and independently evaluated equilibrium diagnostics.

    ``outcomes`` has inflation, output gap, and actual rate columns, all in
    quarterly decimal deviations. ``states`` contains current shocks,
    the lagged actual rate, and the policy-specific inflation history.
    ``notional_rate`` is the unconstrained rule evaluated on these outcomes,
    rather than the rate from a separately solved linear economy.
    Only ``status == 'converged'`` is an accepted constrained equilibrium.
    """

    params: Params
    policy: Policy
    floor: float
    outcomes: Array
    states: Array
    natural_rate_path: Array
    notional_rate: Array
    binding: BoolArray
    iterations: int
    status: str
    diagnostics: dict[str, float]


def _stacked_system(
    linear: Solution, horizon: int, system_matrices: tuple[Array, Array] | None = None
) -> tuple[csr_matrix, Array, Array]:
    """Stack transitions and private equations with an exact linear tail.

    Each period's first rows impose initial states or the state transition
    from the preceding period. The final private-equation rows use next
    period's jump variables from the unconstrained stable graph evaluated
    at next period's endogenous state. Thus slowly decaying policy memory
    is retained even at a finite computational horizon.
    """
    if system_matrices is None:
        N, M, _ = matrices(linear.params, linear.policy)
    else:
        N, M = system_matrices
    ns = len(linear.state_names)
    nw = ns + 3
    matrix = lil_matrix((nw * horizon, nw * horizon))
    graph = np.vstack([np.eye(ns), linear.F])
    terminal = graph @ N[:ns]
    for t in range(horizon):
        r = t * nw
        matrix[r : r + ns, r : r + ns] = np.eye(ns)
        if t:
            matrix[r : r + ns, r - nw : r] = -N[:ns]
        matrix[r + ns : r + nw, r : r + nw] = N[ns:]
        if t + 1 < horizon:
            matrix[r + ns : r + nw, r + nw : r + 2 * nw] = -M[ns:]
        else:
            matrix[r + ns : r + nw, r : r + nw] -= M[ns:] @ terminal
    return matrix.tocsr(), N, M


def _regime_solve(base: csr_matrix, rhs: Array, binding: BoolArray, nw: int, floor: float) -> Array:
    """Solve one proposed regime path, replacing only binding rule rows."""
    matrix = base.tolil()
    target = rhs.copy()
    for t in np.flatnonzero(binding):
        row = int(t) * nw + nw - 1
        matrix.rows[row] = [row]
        matrix.data[row] = [1.0]
        target[row] = floor
    return np.asarray(spsolve(matrix.tocsc(), target)).reshape((-1, nw))


def solve_episode(
    params: Params,
    policy: Policy,
    initial_shocks: Array,
    *,
    horizon: int = 160,
    floor: float | None = None,
    max_iterations: int = 200,
    tolerance: float = 1e-10,
    tail_horizon: int = 2000,
    linear_solution: Solution | None = None,
    system_matrices: tuple[Array, Array] | None = None,
    natural_rate_path: Array | None = None,
    initial_state: Array | None = None,
) -> FloorSolution:
    """Solve a surprise-shock episode with anticipated rate-floor duration.

    Parameters
    ----------
    params, policy
        Source private-economy calibration and announced policy rule.
    initial_shocks : ndarray, shape (3,)
        Initial productivity, spending, and net-markup log deviations.
        All inherited policy states are zero. Future innovations are zero;
        the AR(1) conditional path is known from the impact date onward.
    horizon : int
        Quarters solved jointly before returning to the linear stable graph.
    floor : float or None
        Floor for the nominal-rate deviation in quarterly log units. None
        sets ``log(params.beta)``, corresponding to a zero actual nominal
        rate at the source's zero-inflation steady state. Negative infinity
        removes the constraint for recovery checks.
    max_iterations, tolerance
        Active-set iteration limit and absolute equilibrium tolerance.
    tail_horizon : int
        Additional linear-continuation quarters checked for later binding.
    linear_solution, system_matrices
        Optional matched unconstrained solution and descriptor matrices.
        These support the exact rate-increment rule at rho=1, expressed
        using finite impact gains, where normalized feedback coefficients
        are undefined. Both must be supplied together.
    natural_rate_path : ndarray, shape (horizon,), optional
        Additional deterministic natural-real-rate forcing in the demand
        equation, in quarterly decimal log units. It is announced at the
        impact date and identical across compared policies. Beyond the
        solved horizon it is zero, so declining-path experiments require
        both a negligible terminal forcing and a horizon-convergence check.
    initial_state : ndarray, shape (n_state,), optional
        Complete inherited state for a conditional continuation, including
        lagged actual rate and policy memory. Its first three entries must
        equal ``initial_shocks``. Omitting it preserves the surprise-episode
        convention of zero inherited policy history.

    Returns
    -------
    FloorSolution
        Accepted paths have status ``converged``. A repeated regime is
        reported as ``regime_cycle``; other failures are ``iteration_limit``,
        ``nonfinite_solution``, ``terminal_rebind``, or ``residual_failure``.
        Failed paths are retained for diagnosis and must not be interpreted
        as equilibria or as proof that no equilibrium exists.

    Notes
    -----
    The rule is ``i[t] = max(floor, rho*i[t-1] + feedback[t])`` with inertia
    on the actual lagged rate. It does not propagate an unconstrained shadow
    rate while the floor binds. The algorithm is a stacked regime iteration
    in the spirit of Guerrieri and Iacoviello's piecewise-linear approach.
    """
    if horizon < 2 or tail_horizon < 1 or max_iterations < 1:
        raise ValueError("Positive horizons and iteration limit are required")
    initial = np.asarray(initial_shocks, dtype=float)
    if initial.shape != (3,) or not np.all(np.isfinite(initial)):
        raise ValueError("initial_shocks must contain three finite log deviations")
    bound = float(np.log(params.beta) if floor is None else floor)
    if np.isnan(bound) or bound >= 0:
        raise ValueError("The floor must be below the source steady-state deviation of zero")
    if (linear_solution is None) != (system_matrices is None):
        raise ValueError("Supply both the linear solution and its descriptor matrices")
    linear = solve(params, policy) if linear_solution is None else linear_solution
    ns = len(linear.state_names)
    nw = ns + 3
    base, N, M = _stacked_system(linear, horizon, system_matrices)
    rhs = np.zeros(horizon * nw)
    rhs[:3] = initial
    if initial_state is not None:
        inherited = np.asarray(initial_state, dtype=float)
        if inherited.shape != (ns,) or not np.all(np.isfinite(inherited)):
            raise ValueError("initial_state must contain one finite value per state")
        if not np.array_equal(inherited[:3], initial):
            raise ValueError("initial_state shocks must equal initial_shocks")
        rhs[:ns] = inherited
    demand = (
        np.zeros(horizon)
        if natural_rate_path is None
        else np.asarray(natural_rate_path, dtype=float)
    )
    if demand.shape != (horizon,) or not np.all(np.isfinite(demand)):
        raise ValueError("natural_rate_path must contain one finite forcing per quarter")
    rhs[np.arange(horizon) * nw + ns] = demand
    active = np.zeros(horizon, dtype=bool)
    seen: set[bytes] = set()
    status = "iteration_limit"
    path = np.zeros((horizon, nw))
    notional = np.zeros(horizon)
    for iteration in range(1, max_iterations + 1):
        key = active.tobytes()
        if key in seen:
            status = "regime_cycle"
            break
        seen.add(key)
        path = _regime_solve(base, rhs, active, nw, bound)
        if not np.all(np.isfinite(path)):
            status = "nonfinite_solution"
            break
        notional = path[:, -1] - path @ N[-1]
        updated = notional < bound - tolerance
        if np.array_equal(updated, active):
            status = "converged"
            break
        active = updated

    # Re-evaluate the original equations rather than relying on the solver's
    # regime mask or linear-system residual to establish complementarity.
    states = path[:, :ns]
    outcomes = path[:, [ns + 1, ns, ns + 2]]
    next_state = N[:ns] @ path[-1]
    next_path = np.concatenate([next_state, linear.F @ next_state])
    future = np.vstack([path[1:], next_path])
    residuals = path @ N.T - future @ M.T
    residuals[:, ns] -= demand
    private_error = float(np.max(np.abs(residuals[:, ns : ns + 2])))
    transition_error = float(np.max(np.abs(residuals[:-1, :ns])))
    rule_error = float(np.max(np.abs(outcomes[:, 2] - np.maximum(bound, notional))))
    inertia_error = float(np.max(np.abs(states[1:, 3] - outcomes[:-1, 2])))
    initial_error = float(np.max(np.abs(states[0] - rhs[:ns])))
    tail_min_rate = np.inf
    tail_max_abs = 0.0
    tail_state = next_state.copy()
    for _ in range(tail_horizon):
        tail_outcome = linear.H @ tail_state
        tail_min_rate = min(tail_min_rate, float(tail_outcome[2]))
        tail_max_abs = float(np.max(np.abs(tail_outcome)))
        tail_state = linear.T @ tail_state
    if status == "converged" and tail_min_rate < bound - tolerance:
        status = "terminal_rebind"
    max_error = max(private_error, transition_error, rule_error, inertia_error, initial_error)
    if status == "converged" and max_error > max(1e-8, tolerance * 100):
        status = "residual_failure"
    binding = outcomes[:, 2] <= bound + tolerance
    diagnostics = {
        "private_equation_residual": private_error,
        "state_transition_residual": transition_error,
        "max_rule_residual": rule_error,
        "actual_rate_inertia_residual": inertia_error,
        "initial_state_residual": initial_error,
        "tail_minimum_rate_deviation": tail_min_rate,
        "tail_final_max_abs_outcome": tail_max_abs,
        "checked_tail_quarters": float(tail_horizon),
        "distinct_regimes_tried": float(len(seen)),
        "terminal_natural_rate_forcing": float(demand[-1]),
    }
    return FloorSolution(
        params,
        policy,
        bound,
        outcomes,
        states,
        demand,
        notional,
        binding,
        iteration,
        status,
        diagnostics,
    )


def episode_metrics(solution: FloorSolution, quarters: int = 80) -> dict[str, float]:
    """Summarize a common finite episode in the paper's displayed units.

    Loss sums squared inflation, output-gap, and rate deviations, with
    weights 1, 1, and .02; it is neither an average nor stationary welfare.
    Cumulative gap sums percent output gaps across quarters. The rate-level
    minimum adds back the source positive steady nominal log rate.
    """
    if solution.status != "converged":
        raise ValueError("Cannot score an unverified constrained episode")
    if not 1 <= quarters <= len(solution.outcomes):
        raise ValueError("Metric horizon must lie within the computed episode")
    y = solution.outcomes[:quarters] * np.array([400.0, 100.0, 400.0])
    squared = np.sum(y * y, axis=0)
    return {
        "quarters_scored": float(quarters),
        "inflation_trough_annual_log_pp": float(y[:, 0].min()),
        "output_gap_trough_percent": float(y[:, 1].min()),
        "cumulative_output_gap_percent_quarters": float(y[:, 1].sum()),
        "floor_quarters": float(solution.binding[:quarters].sum()),
        "actual_rate_min_annual_log_pp": float(y[:, 2].min() - 400 * np.log(solution.params.beta)),
        "inflation_squared_sum": float(squared[0]),
        "gap_squared_sum": float(squared[1]),
        "rate_squared_sum": float(squared[2]),
        "finite_episode_loss": float(squared @ np.array([1.0, 1.0, 0.02])),
    }


def solve_impact_episode(
    params: Params,
    kind: str,
    rho: float,
    k_pi: float,
    k_x: float,
    initial_shocks: Array,
    window: int = 12,
    **kwargs: Any,
) -> FloorSolution:
    """Solve a constrained impact-gain rule, including exact rate increments.

    The unconstrained helper independently constructs the descriptor with
    rate row ``i[t] - rho*i[t-1] - k_pi*A[t] - k_x*x[t]``. The identical
    matrices provide both the piecewise regimes and the terminal graph.
    Other keyword arguments are passed to :func:`solve_episode`.
    """
    from eolie.mechanism import solve_impact_descriptor

    linear = solve_impact_descriptor(kind, rho, k_pi, k_x, params, window)
    base_policy = Policy(
        rho=0.0,
        phi_pi=k_pi,
        phi_x=k_x,
        kind=kind,
        window=1 if kind == "current" else window,
        decay=(window - 1) / (window + 1) if kind == "geometric" else 0.0,
    )
    N, M, _ = matrices(params, base_policy)
    N[-1, 3] = -rho
    return solve_episode(
        params,
        linear.policy,
        initial_shocks,
        linear_solution=linear,
        system_matrices=(N, M),
        **kwargs,
    )


def _policy_episode(row: dict[str, Any], initial: Array, **kwargs: Any) -> FloorSolution:
    """Apply one stored, frozen policy to a declared episode."""
    return solve_impact_episode(
        Params(),
        row["kind"],
        row["rho"],
        row["k_pi"],
        row["k_x"],
        initial,
        window=row.get("window", 12),
        **kwargs,
    )


def run_analysis(root: Path) -> dict[str, Any]:
    """Evaluate fixed selected rules on the full declared floor-stress grid.

    Main paths add deterministic natural-rate forcing with impact declines
    2, 4, 6, and 8 annualized log percentage points and persistence .70,
    .85, and .95. Source-distribution shocks are retained as a scale audit.
    Each floor outcome is paired with the identical unconstrained episode.
    Policies are read from the completed tuning and endpoint files rather
    than reoptimized for favorable constrained-episode results.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    output = root / "results"
    figures = root / "figures"
    output.mkdir(exist_ok=True)
    figures.mkdir(exist_ok=True)
    closure_path = output / "eolie_mechanism_closure.json"
    joint_path = output / "eolie_tuned_selected.json"
    endpoint = json.loads(closure_path.read_text())["selected"]
    main_policies = [dict(row, policy_group="exact_increment") for row in endpoint]
    joint_rows = json.loads(joint_path.read_text())["selected"]
    near_policies = [
        dict(row, policy_group="rho_0.995") for row in joint_rows if row["selection"] == "joint"
    ]
    horizon, scored = 320, 80
    records: list[dict[str, Any]] = []
    paths: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    solutions: dict[tuple[str, float, float, bool], FloorSolution] = {}
    onset: list[dict[str, Any]] = []
    horizon_checks: list[dict[str, Any]] = []

    def evaluate(
        policy: dict[str, Any],
        initial: Array,
        demand: Array,
        scenario: dict[str, Any],
        constrained: bool,
    ) -> FloorSolution:
        solution = _policy_episode(
            policy,
            initial,
            horizon=len(demand),
            natural_rate_path=demand,
            floor=None if constrained else -np.inf,
        )
        record = {
            "policy_group": policy["policy_group"],
            "kind": policy["kind"],
            "rho": policy["rho"],
            "k_pi": policy["k_pi"],
            "k_x": policy["k_x"],
            **scenario,
            "constraint": "floor" if constrained else "unconstrained",
            "status": solution.status,
            "iterations": solution.iterations,
            **solution.diagnostics,
        }
        if solution.status == "converged":
            record.update(episode_metrics(solution, scored))
        else:
            failures.append(record.copy())
        records.append(record)
        if scenario["experiment"] == "natural_rate_stress":
            for t in range(scored):
                y = solution.outcomes[t] * np.array([400.0, 100.0, 400.0])
                paths.append(
                    {
                        "policy_group": policy["policy_group"],
                        "kind": policy["kind"],
                        **scenario,
                        "constraint": record["constraint"],
                        "quarter": t,
                        "inflation_annual_log_pp": y[0],
                        "gap_percent": y[1],
                        "actual_rate_annual_log_pp": y[2] - 400 * np.log(Params().beta),
                        "natural_rate_forcing_annual_log_pp": 400 * demand[t],
                        "binding": bool(solution.binding[t]),
                        "status": solution.status,
                    }
                )
        return solution

    for persistence in [0.70, 0.85, 0.95]:
        for policy in main_policies:
            # Homogeneity of the unconstrained episode identifies the first
            # contact with the floor before any regime has changed.
            unit = _policy_episode(
                policy,
                np.zeros(3),
                horizon=horizon,
                floor=-np.inf,
                natural_rate_path=-(persistence ** np.arange(horizon)) / 400,
            )
            onset.append(
                {
                    "kind": policy["kind"],
                    "persistence": persistence,
                    "first_contact_impact_annual_log_pp": float(
                        np.log(Params().beta) / unit.outcomes[:, 2].min()
                    ),
                    "first_contact_quarter": int(np.argmin(unit.outcomes[:, 2])),
                }
            )
        for impact in [2.0, 4.0, 6.0, 8.0]:
            demand = np.asarray(-impact / 400 * persistence ** np.arange(horizon), dtype=float)
            scenario = {
                "experiment": "natural_rate_stress",
                "impact": impact,
                "persistence": persistence,
            }
            for policy in main_policies:
                for constrained in [False, True]:
                    solution = evaluate(policy, np.zeros(3), demand, scenario, constrained)
                    solutions[(policy["kind"], persistence, impact, constrained)] = solution
                    if persistence == 0.95:
                        longer = _policy_episode(
                            policy,
                            np.zeros(3),
                            horizon=2 * horizon,
                            natural_rate_path=-impact / 400 * persistence ** np.arange(2 * horizon),
                            floor=None if constrained else -np.inf,
                        )
                        horizon_checks.append(
                            {
                                "kind": policy["kind"],
                                **scenario,
                                "constraint": "floor" if constrained else "unconstrained",
                                "short_horizon": horizon,
                                "long_horizon": 2 * horizon,
                                "long_status": longer.status,
                                "max_first80_difference_displayed_units": float(
                                    np.max(
                                        np.abs(
                                            solution.outcomes[:scored] - longer.outcomes[:scored]
                                        )
                                        * np.array([400.0, 100.0, 400.0])
                                    )
                                ),
                                "loss_difference": float(
                                    episode_metrics(solution, scored)["finite_episode_loss"]
                                    - episode_metrics(longer, scored)["finite_episode_loss"]
                                )
                                if solution.status == longer.status == "converged"
                                else None,
                            }
                        )

    # Boundary sensitivity uses the same representative persistent stresses,
    # preserving the separately selected rho<=.995 policies without refitting.
    for impact in [6.0, 8.0]:
        persistence = 0.95
        demand = np.asarray(-impact / 400 * persistence ** np.arange(horizon), dtype=float)
        for policy in near_policies:
            for constrained in [False, True]:
                evaluate(
                    policy,
                    np.zeros(3),
                    demand,
                    {
                        "experiment": "natural_rate_stress",
                        "impact": impact,
                        "persistence": persistence,
                    },
                    constrained,
                )

    p = Params()
    for shock, index, scale, direction in [
        ("spending_contraction", 1, p.sd_g, -1),
        ("markup_increase", 2, p.sd_m, 1),
        ("markup_decrease", 2, p.sd_m, -1),
    ]:
        for amplitude in [1.0, 2.0, 3.0, 4.0]:
            initial = np.zeros(3)
            initial[index] = direction * amplitude * scale
            for policy in main_policies:
                for constrained in [False, True]:
                    evaluate(
                        policy,
                        initial,
                        np.zeros(horizon),
                        {
                            "experiment": "source_shock_audit",
                            "source_shock": shock,
                            "source_sd_multiple": amplitude,
                            "initial_log_shock": float(initial[index]),
                        },
                        constrained,
                    )

    frame = pd.DataFrame(records)
    frame.to_csv(output / "eolie_floor_metrics.csv", index=False)
    pd.DataFrame(paths).to_csv(output / "eolie_floor_paths.csv", index=False)
    pd.DataFrame(onset).to_csv(output / "eolie_floor_onset.csv", index=False)
    pd.DataFrame(horizon_checks).to_csv(output / "eolie_floor_horizon.csv", index=False)
    colors = {"current": "#293f50", "rolling": "#127d8a", "geometric": "#ca8648"}
    labels = {
        "current": "Current inflation",
        "rolling": "12-quarter rolling",
        "geometric": "Geometric average",
    }
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.0), sharex=True)
    for row_index, impact in enumerate([6.0, 8.0]):
        for policy in main_policies:
            kind = policy["kind"]
            for constrained in [False, True]:
                solution = solutions[(kind, 0.95, impact, constrained)]
                y = solution.outcomes[:40] * np.array([400.0, 100.0, 400.0])
                y[:, 2] -= 400 * np.log(p.beta)
                for col in range(3):
                    axes[row_index, col].plot(
                        np.arange(40),
                        y[:, col],
                        color=colors[kind],
                        linestyle="-" if constrained else "--",
                        linewidth=2.2,
                        alpha=1 if constrained else 0.4,
                        label=labels[kind] if constrained else None,
                    )
        for col, title in enumerate(["Inflation", "Output gap", "Actual nominal rate"]):
            axes[row_index, col].axhline(0, color="#777777", linewidth=0.6)
            axes[row_index, col].set_title(f"{impact:g}-pp initial natural-rate decline: {title}")
            axes[row_index, col].grid(alpha=0.15)
            axes[row_index, col].set_ylabel("Percent" if col == 1 else "Annualized log pp")
            if row_index == 1:
                axes[row_index, col].set_xlabel("Quarters after the surprise")
    axes[0, 0].legend(frameon=False, fontsize=9)
    fig.suptitle(
        "Rate floor and policy memory: persistent demand stresses (AR coefficient 0.95)\n"
        "Solid: constrained equilibrium; dashed: identical forcing without the floor",
        fontsize=13,
    )
    fig.tight_layout()
    for suffix in ["pdf", "png"]:
        fig.savefig(figures / f"eolie_floor_paths.{suffix}", dpi=180, bbox_inches="tight")
    plt.close(fig)

    main = frame[
        (frame["experiment"] == "natural_rate_stress")
        & (frame["policy_group"] == "exact_increment")
    ]
    paired: list[dict[str, Any]] = []
    for persistence in [0.70, 0.85, 0.95]:
        for impact in [2.0, 4.0, 6.0, 8.0]:
            for policy in main_policies:
                rows = main[
                    (main["kind"] == policy["kind"])
                    & (main["persistence"] == persistence)
                    & (main["impact"] == impact)
                ]
                constrained = rows[rows["constraint"] == "floor"].iloc[0].to_dict()
                free = rows[rows["constraint"] == "unconstrained"].iloc[0].to_dict()
                if constrained["status"] != "converged" or free["status"] != "converged":
                    continue
                paired.append(
                    {
                        "kind": policy["kind"],
                        "persistence": persistence,
                        "impact": impact,
                        "floor_quarters": constrained["floor_quarters"],
                        "constrained_loss": constrained["finite_episode_loss"],
                        "unconstrained_loss": free["finite_episode_loss"],
                        "floor_loss_multiplier": constrained["finite_episode_loss"]
                        / free["finite_episode_loss"],
                        "floor_added_loss": constrained["finite_episode_loss"]
                        - free["finite_episode_loss"],
                        "inflation_trough": constrained["inflation_trough_annual_log_pp"],
                        "gap_trough": constrained["output_gap_trough_percent"],
                        "cumulative_gap": constrained["cumulative_output_gap_percent_quarters"],
                    }
                )
    pd.DataFrame(paired).to_csv(output / "eolie_floor_paired.csv", index=False)
    paired_frame = pd.DataFrame(paired)
    grid_labels = []
    duration_grid, amplification_grid = [], []
    for persistence in [0.70, 0.85, 0.95]:
        for kind in ["current", "rolling", "geometric"]:
            grid_labels.append(f"{labels[kind]} | persistence {persistence:.2f}")
            selected = paired_frame[
                (paired_frame["kind"] == kind) & (paired_frame["persistence"] == persistence)
            ]
            selected = selected.set_index("impact").reindex([2.0, 4.0, 6.0, 8.0])
            duration_grid.append(selected["floor_quarters"].to_numpy())
            amplification_grid.append(selected["floor_loss_multiplier"].to_numpy())
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4), sharey=True)
    for ax, values, title, fmt in zip(
        axes,
        [np.array(duration_grid), np.array(amplification_grid)],
        ["Quarters at the floor", "Episode loss / identical unconstrained loss"],
        [".0f", ".2f"],
    ):
        maximum = float(np.nanmax(values))
        ax.imshow(values, aspect="auto", cmap="Blues", vmin=0, vmax=maximum)
        for (row, col), value in np.ndenumerate(values):
            ax.text(
                col,
                row,
                format(value, fmt),
                ha="center",
                va="center",
                color="white" if value > maximum * 0.65 else "#173044",
            )
        ax.set_xticks(range(4), ["2", "4", "6", "8"])
        ax.set_yticks(range(9), grid_labels)
        ax.set_xlabel("Initial natural-rate decline (annualized log pp)")
        ax.set_title(title, fontsize=11)
        ax.axhline(2.5, color="white", linewidth=2)
        ax.axhline(5.5, color="white", linewidth=2)
    fig.suptitle("Every declared stress scenario: magnitude and persistence determine floor costs")
    fig.tight_layout()
    for suffix in ["pdf", "png"]:
        fig.savefig(figures / f"eolie_floor_grid.{suffix}", dpi=180, bbox_inches="tight")
    plt.close(fig)
    summary = {
        "model": "Eo-Lie private equations; actual-rate floor; deterministic announced forcing",
        "floor_quarterly_deviation": float(np.log(p.beta)),
        "steady_rate_annual_log_pp": float(-400 * np.log(p.beta)),
        "horizon": horizon,
        "scored_quarters": scored,
        "forcing_impacts_annual_log_pp": [2, 4, 6, 8],
        "forcing_persistence": [0.70, 0.85, 0.95],
        "main_policies": [
            {k: row.get(k) for k in ["kind", "rho", "k_pi", "k_x", "window", "decay"]}
            for row in main_policies
        ],
        "policy_input_sha256": {
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [closure_path, joint_path]
        },
        "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "dependency_sha256": {
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [root / "src/eolie/model.py", root / "src/eolie/mechanism.py"]
        },
        "total_episode_solves_recorded": len(records),
        "failures": failures,
        "paired_main_results": paired,
        "onset": onset,
        "horizon_checks": horizon_checks,
        "largest_equation_residual": float(
            frame[["private_equation_residual", "state_transition_residual", "max_rule_residual"]]
            .max()
            .max()
        ),
        "largest_horizon_change_displayed_units": max(
            row["max_first80_difference_displayed_units"] for row in horizon_checks
        ),
        "interpretation": "Finite deterministic stress losses for frozen policies; no future-shock "
        "risk or stationary constrained welfare is evaluated. Direct natural-rate paths are "
        "declared scenarios, not estimated historical shocks.",
    }
    (output / "eolie_floor_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False))
    return summary


def main() -> None:
    """Write reproducible floor comparisons after policy selection completes."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    result = run_analysis(args.root.resolve())
    print(
        json.dumps(
            {
                "solves": result["total_episode_solves_recorded"],
                "failures": len(result["failures"]),
                "max_equation_residual": result["largest_equation_residual"],
                "max_horizon_change": result["largest_horizon_change_displayed_units"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
