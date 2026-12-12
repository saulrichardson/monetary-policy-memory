"""Compare actual-rate and shadow-rate inheritance at a policy lower bound.

The natural-rate disturbance is an explicit AR state. Its stable terminal
continuation is therefore exact, rather than truncated at the solve horizon.
Only the inherited policy-rate state changes between the two conventions.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.linalg import ordqz
from scipy.sparse import csr_matrix, lil_matrix
from scipy.sparse.linalg import splu

from .model import Array, Params, Policy, coefficients, matrices


@dataclass
class ShadowPath:
    """An equilibrium transition and direct economic-equation checks."""

    outcomes: Array
    states: Array
    notional_rate: Array
    binding: Any
    status: str
    iterations: int
    diagnostics: dict[str, float]
    next_outcome: Array
    floor: float
    inheritance: str


class FloorEngine:
    """Cache one policy/persistence descriptor and proposed regime factors.

    ``inheritance='actual'`` inherits the implemented rate; ``'shadow'``
    inherits the notional rate even when it is below the floor. Policy
    records contain kind, rho, k_pi, k_x, window, and decay. No gains are
    retuned for any transition. Rates and inflation are quarterly logs.
    """

    def __init__(
        self,
        policy: dict[str, Any],
        persistence: float,
        inheritance: str = "actual",
        horizon: int = 160,
        params: Params = Params(),
        floor: float | None = None,
    ) -> None:
        if inheritance not in {"actual", "shadow"}:
            raise ValueError("inheritance must be actual or shadow")
        if not 0 <= persistence < 1 or horizon < 80:
            raise ValueError("Require stable persistence and at least 80 quarters")
        if not 0 <= float(policy["rho"]) <= 1:
            raise ValueError("rho must lie in [0,1]")
        self.policy = policy
        self.params = params
        self.persistence = persistence
        self.inheritance = inheritance
        self.horizon = horizon
        self.floor = float(np.log(params.beta) if floor is None else floor)
        if np.isnan(self.floor) or self.floor >= 0:
            raise ValueError("Floor must be below the steady rate")
        accumulator = policy["kind"] == "accumulator"
        q = Policy(
            rho=0,
            phi_pi=float(policy["k_pi"]),
            phi_x=float(policy["k_x"]),
            kind="geometric" if accumulator else str(policy["kind"]),
            window=int(policy.get("window", 12)),
            decay=0.0 if accumulator else float(policy.get("decay", 11 / 13)),
        )
        n0, m0, names = matrices(params, q)
        n0[-1, 3] = -float(policy["rho"])
        if accumulator:
            decay = float(policy["decay"])
            if not 0 <= decay <= 1:
                raise ValueError("Accumulator decay must lie in [0,1]")
            n0[4, 4] = decay
            n0[4, len(names)+1] = 1
            n0[-1, 4] = -float(policy["k_pi"])*decay
            n0[-1, len(names)+1] = -float(policy["k_pi"])
        old_ns = len(names)
        ns = old_ns + 1
        nw = ns + 3
        take = np.r_[np.arange(old_ns), np.arange(old_ns + 1, nw)]
        n = np.zeros((nw, nw))
        m = np.zeros_like(n)
        n[np.ix_(take, take)] = n0
        m[np.ix_(take, take)] = m0
        n[old_ns, old_ns] = persistence
        m[old_ns, old_ns] = 1
        n[ns, old_ns] = -1  # a*x + i - a*E[x'] - E[pi'] = r_n
        if inheritance == "shadow":
            n[3] = -n[-1]
            n[3, -1] += 1
        _, _, aa, bb, _, z = ordqz(n, m, sort="iuc", output="complex")
        roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
        if np.sum(abs(roots) < 1 - 1e-9) != ns:
            raise ValueError("Policy lacks a unique stable unconstrained tail")
        f = np.linalg.solve(z[:ns, :ns].T, z[ns:, :ns].T).T
        if np.max(abs(f.imag)) > 1e-8:
            raise ValueError("Complex stable graph")
        f = f.real
        graph = np.vstack([np.eye(ns), f])
        transition = n[:ns] @ graph
        self.graph_error = float(np.max(abs(n @ graph - m @ graph @ transition)))
        self.n, self.m, self.f, self.transition = n, m, f, transition
        self.ns, self.nw, self.natural_index = ns, nw, old_ns
        stacked = lil_matrix((horizon * nw, horizon * nw))
        for t in range(horizon):
            j = t * nw
            stacked[j : j + ns, j : j + ns] = np.eye(ns)
            if t:
                stacked[j : j + ns, j - nw : j] = -n[:ns]
            stacked[j + ns : j + nw, j : j + nw] = n[ns:]
            if t + 1 < horizon:
                stacked[j + ns : j + nw, j + nw : j + 2 * nw] = -m[ns:]
            else:
                stacked[j + ns : j + nw, j : j + nw] -= m[ns:] @ graph @ n[:ns]
        self.base: csr_matrix = stacked.tocsr()
        self.factors: dict[bytes, Any] = {}

    def _factor(self, active: Any) -> Any:
        key = active.tobytes()
        if key not in self.factors:
            a = self.base.tolil()
            for t in np.flatnonzero(active):
                row = int(t) * self.nw + self.nw - 1
                a.rows[row] = [row]
                a.data[row] = [1.0]
            if len(self.factors) >= 24:
                del self.factors[next(iter(self.factors))]
            self.factors[key] = splu(a.tocsc())
        return self.factors[key]

    def solve(
        self,
        depth: float,
        *,
        initial_shocks: Array | None = None,
        max_iterations: int = 250,
        tolerance: float = 1e-10,
    ) -> ShadowPath:
        """Solve a decline of ``depth`` annualized pp and verify equations.

        All inherited policy states initially equal zero. Future innovations
        equal zero; the entire conditional path is anticipated at impact.
        No failed path is assigned an economic score by :func:`metrics`.
        """
        ns, nw, horizon = self.ns, self.nw, self.horizon
        initial = np.zeros(ns)
        if initial_shocks is not None:
            shocks = np.asarray(initial_shocks)
            if shocks.shape != (3,) or not np.all(np.isfinite(shocks)):
                raise ValueError("initial_shocks must be three finite values")
            initial[:3] = shocks
        if not np.isfinite(depth):
            raise ValueError("depth must be finite")
        initial[self.natural_index] = -depth / 400
        rhs = np.zeros(nw * horizon)
        rhs[:ns] = initial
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
            target = rhs.copy()
            target[np.flatnonzero(active) * nw + nw - 1] = self.floor
            path = self._factor(active).solve(target).reshape(horizon, nw)
            if not np.all(np.isfinite(path)):
                status = "nonfinite_solution"
                break
            notional = path[:, -1] - path @ self.n[-1]
            updated = notional < self.floor - tolerance
            if np.array_equal(updated, active):
                status = "converged"
                break
            active = updated
        states = path[:, :ns]
        outcomes = path[:, [ns + 1, ns, ns + 2]]
        next_state = self.n[:ns] @ path[-1]
        next_jumps = self.f @ next_state
        next_outcome = next_jumps[[1, 0, 2]]
        future = np.vstack([outcomes[1:], next_outcome])
        c = coefficients(self.params)
        # Direct IS, Phillips, feedback, and memory checks do not reuse the
        # stacked-equation residual or active mask as their acceptance test.
        private = np.column_stack([
            c["a"] * (outcomes[:, 1] - future[:, 1])
            + outcomes[:, 2] - future[:, 0]
            - c["natural_rate_z"] * states[:, 0]
            - c["natural_rate_g"] * states[:, 1]
            - states[:, self.natural_index],
            outcomes[:, 0] - self.params.beta * future[:, 0]
            - c["kappa"] * outcomes[:, 1] - c["markup_loading"] * states[:, 2],
        ])
        if self.policy["kind"] == "current":
            average = outcomes[:, 0]
        elif self.policy["kind"] == "rolling":
            average = (outcomes[:, 0] + states[:, 4:self.natural_index].sum(axis=1)) / int(
                self.policy["window"]
            )
        elif self.policy["kind"] == "geometric":
            decay = float(self.policy["decay"])
            average = (1 - decay) * outcomes[:, 0] + decay * states[:, 4]
        else:
            average = outcomes[:, 0] + float(self.policy["decay"]) * states[:, 4]
        desired = (
            float(self.policy["rho"]) * states[:, 3]
            + float(self.policy["k_pi"]) * average
            + float(self.policy["k_x"]) * outcomes[:, 1]
        )
        inherited = outcomes[:, 2] if self.inheritance == "actual" else desired
        errors = {
            "private_equation_residual": float(np.max(abs(private))),
            "rule_residual": float(np.max(abs(outcomes[:, 2] - np.maximum(self.floor, desired)))),
            "notional_residual": float(np.max(abs(notional - desired))),
            "inheritance_residual": float(np.max(abs(states[1:, 3] - inherited[:-1]))),
            "state_transition_residual": float(np.max(abs(states[1:] - path[:-1] @ self.n[:ns].T))),
            "initial_state_residual": float(np.max(abs(states[0] - initial))),
            "stable_graph_residual": self.graph_error,
        }
        tail_minimum = np.inf
        for _ in range(2000):
            yy = self.f @ next_state
            tail_minimum = min(tail_minimum, float(yy[2]))
            next_state = self.transition @ next_state
        if status == "converged" and tail_minimum < self.floor - tolerance:
            status = "terminal_rebind"
        if status == "converged" and max(errors.values()) > 1e-8:
            status = "residual_failure"
        errors["tail_minimum_rate"] = tail_minimum
        errors["last_binding_quarter"] = float(np.flatnonzero(active)[-1]) if active.any() else -1
        return ShadowPath(
            outcomes, states, notional, outcomes[:, 2] <= self.floor + tolerance,
            status, iteration, errors, next_outcome, self.floor, self.inheritance,
        )


def metrics(path: ShadowPath, quarters: int = 80) -> dict[str, float]:
    """Score accepted outcomes in the same finite-episode objective."""
    if path.status != "converged":
        raise ValueError("Cannot score a failed equilibrium")
    if not 1 <= quarters <= len(path.outcomes):
        raise ValueError("Invalid scoring horizon")
    y = path.outcomes[:quarters] * np.array([400, 100, 400])
    return {
        "loss": float(np.sum(y**2 @ np.array([1, 1, .02]))),
        "floor_quarters": float(path.binding[:quarters].sum()),
        "inflation_trough": float(y[:, 0].min()),
        "gap_trough": float(y[:, 1].min()),
        "max_abs_inflation": float(abs(y[:, 0]).max()),
        "max_abs_gap": float(abs(y[:, 1]).max()),
        "cumulative_gap": float(y[:, 1].sum()),
        "price_level_endpoint": float(np.sum(y[:, 0]) / 4),
    }


def make_figures(root: Path, frame: pd.DataFrame, paths: pd.DataFrame, suffix: str) -> None:
    """Plot the shape comparison and the policy-path mechanism."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    tag = f"{suffix.lstrip('_')}_" if suffix else ""
    pivot = frame.pivot(index=["inheritance", "depth", "persistence"], columns="kind", values="loss")
    comparisons = pivot.reset_index()
    comparisons["fading_gain"] = 100 * (1 - comparisons["geometric"] / comparisons["rolling"])
    comparisons["shape_winner"] = np.select(
        [comparisons.fading_gain.isna(), comparisons.fading_gain > 1,
         comparisons.fading_gain < -1],
        ["unresolved", "geometric", "rolling"], default="within_1_percent",
    )
    comparisons["best_rule"] = comparisons[["current", "rolling", "geometric"]].idxmin(axis=1)
    complete = comparisons[["current", "rolling", "geometric"]].notna().all(axis=1)
    comparisons.loc[~complete, "best_rule"] = "unresolved"
    inflation_size = frame.get("max_abs_inflation", abs(frame.inflation_trough))
    gap_size = frame.get("max_abs_gap", abs(frame.gap_trough))
    excursions = frame.assign(
        large_response=(inflation_size > 10) | (gap_size > 10)
    ).groupby(["inheritance", "depth", "persistence"])["large_response"].any()
    comparisons = comparisons.merge(excursions.reset_index(), on=["inheritance", "depth", "persistence"])
    inheritance_comparison = frame.pivot(
        index=["depth", "persistence", "kind"], columns="inheritance", values="loss"
    ).reset_index()
    inheritance_comparison["shadow_reduction_percent"] = 100 * (
        1-inheritance_comparison["shadow"]/inheritance_comparison["actual"]
    )
    inheritance_comparison.to_csv(
        root / f"results/eolie_shadow_{tag}inheritance_comparison.csv", index=False
    )
    comparisons.to_csv(root / f"results/eolie_shadow_{tag}comparison.csv", index=False)
    vmax = min(50., max(1.01, float(abs(comparisons.fading_gain).max())))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), constrained_layout=True)
    for ax, inheritance in zip(axes, ("actual", "shadow")):
        d = comparisons[comparisons.inheritance == inheritance]
        z = d.pivot(index="depth", columns="persistence", values="fading_gain")
        im = ax.pcolormesh(z.columns, z.index, z.values, shading="nearest", cmap="PuOr",
                           norm=TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax))
        if z.min().min() < 0 < z.max().max():
            ax.contour(z.columns, z.index, z.values, levels=[0], colors="black", linewidths=.7)
        ax.contourf(z.columns, z.index, z.values, levels=[-1,1], colors=["#dedede"])
        large = d.pivot(index="depth", columns="persistence", values="large_response")
        ax.contourf(large.columns, large.index, large.values.astype(float), levels=[.5,1.5],
                    colors="none", hatches=["///"])
        ax.set_title(f"Inherit {inheritance} rate")
        ax.set_xlabel("Natural-rate persistence")
        ax.set_ylabel("Initial decline (annualized pp)")
    fig.colorbar(im, ax=axes, label="Fading loss reduction vs rolling (%)", extend="both")
    fig.suptitle("Memory-shape rankings depend on the floor commitment\nGray: difference below 1%; hatched: extreme responses; white: unresolved")
    for ext in ("pdf", "png"):
        fig.savefig(root / f"figures/eolie_shadow_{tag}map.{ext}", dpi=180)
    plt.close(fig)
    colors = {"current": "#34495e", "rolling": "#c06a2b", "geometric": "#00828b"}
    labels = {"current": "Current inflation", "rolling": "Rolling average", "geometric": "Fading average"}
    if "signal" in frame and (frame.signal == "accumulator").any():
        labels["geometric"] = "Accumulated inflation"
    fig, axes = plt.subplots(3, 2, figsize=(10, 8), sharey="row", constrained_layout=True)
    d = paths[(paths.depth == 8) & np.isclose(paths.persistence, .95) & (paths.quarter < 40)]
    for col, inheritance in enumerate(("actual", "shadow")):
        for kind, x in d[d.inheritance == inheritance].groupby("kind", sort=False):
            for row, key in enumerate(("nominal_rate", "real_rate_gap", "price_level")):
                axes[row, col].plot(x.quarter, x[key], color=colors[kind], label=labels[kind])
        axes[0, col].set_title(f"Inherit {inheritance} rate")
        axes[0, col].axhline(0, color="gray", linewidth=.7)
        axes[2, col].set_xlabel("Quarters after initial shock")
    axes[0, 0].set_ylabel("Nominal rate (annualized pp)")
    axes[1, 0].set_ylabel("Real-rate gap (annualized pp)")
    axes[2, 0].set_ylabel("Price-level deviation (%)")
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("The same severe downturn, different promises after zero")
    for ext in ("pdf", "png"):
        fig.savefig(root / f"figures/eolie_shadow_{tag}paths.{ext}", dpi=180)
    plt.close(fig)


def run(root: Path, policy_file: Path | None = None, suffix: str = "", selection: str = "selected",
        representatives_only: bool = False) -> dict[str, Any]:
    """Run a declared grid with frozen policies and horizon checks."""
    tag = f"{suffix.lstrip('_')}_" if suffix else ""
    if policy_file is None:
        policy_file = root / "results/eolie_mechanism_closure.json"
    elif not policy_file.is_absolute():
        policy_file = root / policy_file
    records = json.loads(policy_file.read_text())[selection]
    depths = np.array([6., 8.]) if representatives_only else np.round(np.arange(4, 9.001, .25), 8)
    persistences = np.array([.95]) if representatives_only else np.round(np.arange(.88, .97001, .01), 8)
    rows, path_rows, checks = [], [], []
    for q in records:
        family = "geometric" if q["kind"] == "accumulator" else q["kind"]
        for persistence in persistences:
            for inheritance in ("actual", "shadow"):
                engine = FloorEngine(q, float(persistence), inheritance)
                free = FloorEngine(q, float(persistence), inheritance, floor=-np.inf)
                unit_free = free.solve(1)
                free_loss = metrics(unit_free)["loss"]
                for depth in depths:
                    solution = engine.solve(float(depth))
                    r: dict[str, Any] = {
                        "kind": family, "signal": q["kind"], "depth": float(depth),
                        "persistence": float(persistence), "inheritance": inheritance,
                        "status": solution.status, "iterations": solution.iterations,
                        **solution.diagnostics,
                    }
                    if solution.status == "converged":
                        r.update(metrics(solution))
                        r["unconstrained_loss"] = free_loss * depth**2
                        r["amplification"] = r["loss"] / r["unconstrained_loss"]
                    else:
                        r.update({"loss": np.nan, "floor_quarters": np.nan})
                    rows.append(r)
                    if depth in (6, 8) and persistence == .95:
                        doubled = FloorEngine(q, float(persistence), inheritance, horizon=320).solve(float(depth))
                        error = float(np.max(abs(solution.outcomes[:80] - doubled.outcomes[:80]) * np.array([400, 100, 400])))
                        checks.append({"kind": q["kind"], "inheritance": inheritance,
                                       "depth": depth, "persistence": persistence,
                                       "status160": solution.status, "status320": doubled.status,
                                       "first80_max_difference_pp": error})
                        c = coefficients(engine.params)
                        natural = (c["natural_rate_z"] * solution.states[:, 0]
                                   + c["natural_rate_g"] * solution.states[:, 1]
                                   + solution.states[:, engine.natural_index])
                        future_pi = np.r_[solution.outcomes[1:, 0], solution.next_outcome[0]]
                        price = 100 * np.cumsum(solution.outcomes[:, 0])
                        for t in range(len(solution.outcomes)):
                            y = solution.outcomes[t]
                            path_rows.append({"kind": family, "signal": q["kind"], "inheritance": inheritance,
                                "depth": depth, "persistence": persistence, "quarter": t,
                                "inflation": 400*y[0], "gap": 100*y[1],
                                "nominal_rate": 400*(y[2]-np.log(engine.params.beta)),
                                "shadow_rate": 400*(solution.notional_rate[t]-np.log(engine.params.beta)),
                                "real_rate_gap": 400*(y[2]-future_pi[t]-natural[t]),
                                "price_level": price[t]})
                # Worst declared persistence/severity receives a tail-horizon check as well.
                if not representatives_only and persistence == persistences[-1]:
                    a = engine.solve(float(depths[-1]))
                    b = FloorEngine(q, float(persistence), inheritance, horizon=320).solve(float(depths[-1]))
                    checks.append({"kind": q["kind"], "inheritance": inheritance,
                        "depth": depths[-1], "persistence": persistence,
                        "status160": a.status, "status320": b.status,
                        "first80_max_difference_pp": float(np.max(abs(a.outcomes[:80]-b.outcomes[:80])*np.array([400,100,400])))})
        print(f"Completed shadow-floor map: {q['kind']}", flush=True)
    frame, paths = pd.DataFrame(rows), pd.DataFrame(path_rows)
    (root / "results").mkdir(exist_ok=True)
    (root / "figures").mkdir(exist_ok=True)
    frame.to_csv(root / f"results/eolie_shadow_{tag}grid.csv", index=False)
    paths.to_csv(root / f"results/eolie_shadow_{tag}paths.csv", index=False)
    pd.DataFrame(checks).to_csv(root / f"results/eolie_shadow_{tag}horizon.csv", index=False)
    representative = frame[np.isclose(frame.persistence, .95) & frame.depth.isin([6, 8])]
    summary = {
        "policy_source": str(policy_file.relative_to(root)), "policy_selection": selection, "selected": records,
        "grid": {"depths": depths.tolist(), "persistences": persistences.tolist()},
        "equilibria": len(frame), "failures": int((frame.status != "converged").sum()),
        "maximum_direct_residual": float(frame[[c for c in frame if c.endswith("residual")]].max().max()),
        "maximum_horizon_difference_pp": max(c["first80_max_difference_pp"] for c in checks),
        "extreme_response_screen": "Hatch a cell if any compared rule reaches absolute output gap above 10 log percent or inflation above 10 annualized log pp within 80 quarters. This is a transparency screen, not a certified approximation-error bound.",
        "representative": representative.to_dict(orient="records"),
        "horizon_checks": checks,
        "interpretation": "Same frozen policies and shock paths; actual versus shadow inheritance changes makeup commitment. Conditional 80-quarter episode loss, not stochastic welfare.",
    }
    (root / f"results/eolie_shadow_{tag}summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    if not representatives_only:
        make_figures(root, frame, paths, suffix)
    print(json.dumps({k:v for k,v in summary.items() if k not in {"selected","representative","horizon_checks","grid"}}, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--policies", type=Path)
    parser.add_argument("--suffix", default="")
    parser.add_argument("--selection", default="selected")
    parser.add_argument("--representatives-only", action="store_true")
    args = parser.parse_args()
    run(args.root.resolve(), args.policies, args.suffix, args.selection, args.representatives_only)


if __name__ == "__main__":
    main()
