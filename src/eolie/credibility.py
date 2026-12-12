"""Absorbing policy-abandonment risk with branch-consistent expectations.

A surviving announced rule switches permanently to a specified current-
inflation rule with probability ``hazard`` between quarters. Every possible
switch has its own deterministic constrained continuation. Conditional
survival paths and probability-weighted realized losses are distinct outputs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.linalg import ordqz
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import splu

from .model import Array, Params, coefficients
from .shadow_floor import FloorEngine

SCALE = np.array([400., 100., 400.])


@dataclass
class CredibilityPath:
    """Survival path and absorbing branches beginning next quarter.

    ``branches[t]`` is the fallback path if abandonment occurs at t+1.
    Outcomes are ordered inflation, gap, rate; rates are deviations.
    """

    outcomes: Array
    states: Array
    branches: Array
    branch_states: Array
    expected_next: Array
    notional_rate: Array
    binding: Any
    branch_binding: Any
    hazard: float
    floor: float
    inheritance: str
    status: str
    iterations: int
    diagnostics: dict[str, float]


class CredibilityEngine:
    """Solve the survival spine and all absorbing branches by elimination.

    The fallback is current inflation with actual-rate inheritance. Its
    states inherit the physical shocks and the last *implemented* rate.
    Announced-rule coefficients remain fixed; no discretionary optimizer is
    implied. Both regimes share the same private equations and rate floor.
    """

    def __init__(self, policy: dict[str, Any], fallback: dict[str, Any],
                 persistence: float = .95, inheritance: str = "actual",
                 hazard: float = .05, horizon: int = 160,
                 params: Params = Params(), floor: float | None = None) -> None:
        if not 0 <= hazard <= 1:
            raise ValueError("hazard must lie in [0,1]")
        if fallback["kind"] != "current":
            raise ValueError("The common fallback must use current inflation")
        self.s = FloorEngine(policy, persistence, inheritance, horizon, params, floor)
        self.b = FloorEngine(fallback, persistence, "actual", horizon, params, floor)
        self.hazard, self.horizon = float(hazard), horizon
        self.inheritance, self.policy, self.fallback = inheritance, policy, fallback
        self.floor, self.params = self.s.floor, params
        # Reset is a transition from surviving full variables at t to
        # fallback predetermined states at t+1. Shadow/inflation ledgers
        # do not survive; lag_actual_rate = implemented i_t.
        reset = np.zeros((self.b.ns, self.s.nw))
        reset[:3, :3] = np.diag([params.rho_z, params.rho_g, params.rho_m])
        reset[3, -1] = 1
        reset[self.b.natural_index, self.s.natural_index] = persistence
        self.reset = reset
        self.mj = self.s.m[self.s.ns:, self.s.ns:]
        n, m = self.s.n.copy(), self.s.m.copy()
        n[self.s.ns:] -= hazard * self.mj @ self.b.f @ reset
        m[self.s.ns:] *= 1-hazard
        _, _, aa, bb, _, z = ordqz(n, m, sort="iuc", output="complex")
        roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
        if np.sum(abs(roots) < 1-1e-9) != self.s.ns:
            raise ValueError("No unique stable hazard-consistent continuation")
        f = np.linalg.solve(z[:self.s.ns, :self.s.ns].T,
                            z[self.s.ns:, :self.s.ns].T).T
        if np.max(abs(f.imag)) > 1e-8:
            raise ValueError("Complex credibility graph")
        self.f = f.real
        self.graph = np.vstack([np.eye(self.s.ns), self.f])
        self.transition = self.s.n[:self.s.ns] @ self.graph
        self.graph_error = float(np.max(abs(n @ self.graph - m @ self.graph @ self.transition)))
        self.affines: dict[bytes, tuple[Array, Array]] = {}

    def _branch_affine(self, active: Any) -> tuple[Array, Array]:
        """Full absorbing continuation affine in its initial state."""
        key = active.tobytes()
        if key not in self.affines:
            rhs = np.zeros((self.b.nw*self.horizon, self.b.ns+1))
            rhs[:self.b.ns, :self.b.ns] = np.eye(self.b.ns)
            rhs[np.flatnonzero(active)*self.b.nw+self.b.nw-1, -1] = self.floor
            solution = self.b._factor(active).solve(rhs).reshape(
                self.horizon, self.b.nw, self.b.ns+1)
            if len(self.affines) > 256:
                del self.affines[next(iter(self.affines))]
            self.affines[key] = (solution[:, :, :-1], solution[:, :, -1])
        return self.affines[key]

    def solve(self, depth: float = 8., *, max_iterations: int = 150,
              tolerance: float = 1e-10) -> CredibilityPath:
        """Solve conditional paths after an initial natural-rate disturbance."""
        if not np.isfinite(depth):
            raise ValueError("Finite disturbance required")
        if max_iterations < 1:
            raise ValueError("Positive iteration limit required")
        ns, nw, h, lam = self.s.ns, self.s.nw, self.horizon, self.hazard
        initial = np.zeros(ns)
        initial[self.s.natural_index] = -depth/400
        active = np.zeros(h, dtype=bool)
        branch_active = np.zeros((h, h), dtype=bool)
        path = np.zeros((h, nw))
        branches = np.zeros((h, h, self.b.nw))
        status = "iteration_limit"
        seen: set[bytes] = set()
        for iteration in range(1, max_iterations+1):
            key = active.tobytes()+branch_active.tobytes()
            if key in seen:
                status = "regime_cycle"
                break
            seen.add(key)
            affines = [self._branch_affine(mask) for mask in branch_active]
            a = lil_matrix((h*nw, h*nw))
            rhs = np.zeros(h*nw)
            rhs[:ns] = initial
            for t, (linear, constant) in enumerate(affines):
                j = t*nw
                a[j:j+ns, j:j+ns] = np.eye(ns)
                if t:
                    a[j:j+ns, j-nw:j] = -self.s.n[:ns]
                now = self.s.n[ns:].copy()
                now -= lam*self.mj @ linear[0, self.b.ns:] @ self.reset
                a[j+ns:j+nw, j:j+nw] = now
                rhs[j+ns:j+nw] = lam*self.mj @ constant[0, self.b.ns:]
                if t+1 < h:
                    a[j+ns:j+nw, j+nw:j+2*nw] = -(1-lam)*self.s.m[ns:]
                else:
                    a[j+ns:j+nw, j:j+nw] -= (
                        (1-lam)*self.mj @ self.f @ self.s.n[:ns])
                if active[t]:
                    row = j+nw-1
                    a.rows[row], a.data[row] = [row], [1.]
                    rhs[row] = self.floor
            path = splu(a.tocsc()).solve(rhs).reshape(h, nw)
            if not np.all(np.isfinite(path)):
                status = "nonfinite_solution"
                break
            starts = path @ self.reset.T
            for t, (linear, constant) in enumerate(affines):
                branches[t] = np.einsum("tvs,s->tv", linear, starts[t])+constant
            desired = path[:, -1] - path @ self.s.n[-1]
            bdesired = branches[:, :, -1] - branches @ self.b.n[-1]
            updated = desired < self.floor-tolerance
            bupdated = bdesired < self.floor-tolerance
            if np.array_equal(updated, active) and np.array_equal(bupdated, branch_active):
                status = "converged"
                break
            active, branch_active = updated, bupdated
        y = path[:, [ns+1, ns, ns+2]]
        by = branches[:, :, [self.b.ns+1, self.b.ns, self.b.ns+2]]
        terminal = self.f @ (self.s.n[:ns] @ path[-1])
        sfuture = np.vstack([y[1:], terminal[[1, 0, 2]]])
        expected = (1-lam)*sfuture + lam*by[:, 0]
        desired = path[:, -1] - path @ self.s.n[-1]
        diagnostic = self._diagnostics(path, branches, expected, initial)
        if status == "converged" and max(
                v for k, v in diagnostic.items() if k.endswith("residual")) > 1e-8:
            status = "residual_failure"
        if status == "converged" and diagnostic["tail_minimum_rate"] < self.floor-tolerance:
            status = "terminal_rebind"
        return CredibilityPath(y, path[:, :ns], by, branches[:, :, :self.b.ns],
                               expected, desired, y[:, 2] <= self.floor+tolerance,
                               by[:, :, 2] <= self.floor+tolerance,
                               lam, self.floor, self.inheritance, status, iteration, diagnostic)

    def _diagnostics(self, path: Array, branches: Array, future: Array,
                     initial: Array) -> dict[str, float]:
        """Check economic equations directly, including every fallback branch."""
        c, ns = coefficients(self.params), self.s.ns
        y = path[:, [ns+1, ns, ns+2]]
        state = path[:, :ns]
        private = np.column_stack([
            c["a"]*(y[:, 1]-future[:, 1])+y[:, 2]-future[:, 0]
            -c["natural_rate_z"]*state[:, 0]-c["natural_rate_g"]*state[:, 1]
            -state[:, self.s.natural_index],
            y[:, 0]-self.params.beta*future[:, 0]-c["kappa"]*y[:, 1]
            -c["markup_loading"]*state[:, 2]])
        q = self.policy
        if q["kind"] == "current":
            average = y[:, 0]
        elif q["kind"] == "rolling":
            average = (y[:, 0]+state[:, 4:self.s.natural_index].sum(axis=1))/q["window"]
        elif q["kind"] == "geometric":
            average = (1-q["decay"])*y[:, 0]+q["decay"]*state[:, 4]
        else:
            average = y[:, 0]+q["decay"]*state[:, 4]
        desired = q["rho"]*state[:, 3]+q["k_pi"]*average+q["k_x"]*y[:, 1]
        inherited = y[:, 2] if self.inheritance == "actual" else desired
        bns = self.b.ns
        by = branches[:, :, [bns+1, bns, bns+2]]
        bstates = branches[:, :, :bns]
        next_bstates = branches[:, -1] @ self.b.n[:bns].T
        bterminal = next_bstates @ self.b.f.T
        bfuture = np.concatenate([by[:, 1:], bterminal[:, None, [1, 0, 2]]], axis=1)
        bprivate = np.stack([
            c["a"]*(by[:, :, 1]-bfuture[:, :, 1])+by[:, :, 2]-bfuture[:, :, 0]
            -c["natural_rate_z"]*bstates[:, :, 0]-c["natural_rate_g"]*bstates[:, :, 1]
            -bstates[:, :, self.b.natural_index],
            by[:, :, 0]-self.params.beta*bfuture[:, :, 0]-c["kappa"]*by[:, :, 1]
            -c["markup_loading"]*bstates[:, :, 2]], axis=-1)
        bdesired = (self.fallback["rho"]*bstates[:, :, 3]
                    +self.fallback["k_pi"]*by[:, :, 0]+self.fallback["k_x"]*by[:, :, 1])
        starts = path @ self.reset.T
        residuals = {
            "private_equation_residual": float(np.max(abs(private))),
            "policy_max_residual": float(np.max(abs(y[:, 2]-np.maximum(self.floor, desired)))),
            "inheritance_residual": float(np.max(abs(state[1:, 3]-inherited[:-1]))),
            "state_transition_residual": float(np.max(abs(state[1:]-path[:-1] @ self.s.n[:ns].T))),
            "initial_state_residual": float(np.max(abs(state[0]-initial))),
            "fallback_private_residual": float(np.max(abs(bprivate))),
            "fallback_max_residual": float(np.max(abs(by[:, :, 2]-np.maximum(self.floor, bdesired)))),
            "fallback_transition_residual": float(np.max(abs(
                bstates[:, 1:]-branches[:, :-1] @ self.b.n[:bns].T))),
            "fallback_reset_residual": float(np.max(abs(bstates[:, 0]-starts))),
            "hazard_tail_graph_residual": self.graph_error,
        }
        # All already-started fallback tails plus 400 possible post-horizon
        # switch states; each is continued 2,000 quarters under its graph.
        snext = self.s.n[:ns] @ path[-1]
        tail_min = np.inf
        tail_starts = []
        for _ in range(400):
            sw = self.graph @ snext
            tail_min = min(tail_min, float(sw[-1]))
            tail_starts.append(self.reset @ sw)
            snext = self.transition @ snext
        tails = np.vstack([next_bstates, np.array(tail_starts)])
        for _ in range(2000):
            tail_min = min(tail_min, float(np.min(tails @ self.b.f[2])))
            tails = tails @ self.b.transition.T
        residuals["tail_minimum_rate"] = tail_min
        residuals["survival_spectral_radius"] = float(max(abs(np.linalg.eigvals(self.transition))))
        return residuals


def _one_path_metrics(y: Array, binding: Any) -> dict[str, float]:
    shown = y*SCALE
    gap = shown[:, 1]
    return {
        "loss": float(np.sum(shown**2 @ np.array([1., 1., .02]))),
        "gap_trough": float(gap.min()),
        "inflation_trough": float(shown[:, 0].min()),
        "inflation_peak": float(shown[:, 0].max()),
        "floor_quarters": float(np.sum(binding)),
        "contraction_quarters_below_minus_0_1": float(np.sum(gap < -.1)),
        "cumulative_output_shortfall": float(-np.minimum(gap, 0).sum()),
        "cumulative_gap": float(gap.sum()),
        "price_level_endpoint": float(shown[:, 0].sum()/4),
    }


def metrics(path: CredibilityPath, quarters: int = 80) -> dict[str, float]:
    """Report conditional survival and expected realized path statistics.

    Expected loss averages squared outcomes across switching dates. It is
    deliberately not the quadratic loss of the expected outcome path.
    Expected trough averages each realization's trough, not its dated means.
    """
    if path.status != "converged":
        raise ValueError("Cannot score a failed credibility equilibrium")
    if not 1 <= quarters <= len(path.outcomes):
        raise ValueError("Invalid scoring horizon")
    conditional = _one_path_metrics(path.outcomes[:quarters], path.binding[:quarters])
    survive = 1-path.hazard
    expected = {k: survive**(quarters-1)*v for k, v in conditional.items()}
    total_weight = survive**(quarters-1)
    for switch in range(1, quarters):
        probability = survive**(switch-1)*path.hazard
        y = np.vstack([path.outcomes[:switch], path.branches[switch-1, :quarters-switch]])
        bind = np.r_[path.binding[:switch], path.branch_binding[switch-1, :quarters-switch]]
        for k, v in _one_path_metrics(y, bind).items():
            expected[k] += probability*v
        total_weight += probability
    return {**{f"survival_{k}": v if path.hazard < 1 else np.nan
               for k, v in conditional.items()},
            **{f"expected_{k}": v for k, v in expected.items()},
            "realization_probability_sum": total_weight,
            "four_quarter_survival_probability": survive**4,
            "eight_quarter_survival_probability": survive**8,
            "initial_gap": float(path.outcomes[0, 1]*100),
            "initial_inflation": float(path.outcomes[0, 0]*400)}


def expected_path(path: CredibilityPath, quarters: int = 80) -> Array:
    """Mean outcomes at every calendar date, accounting for all switch dates."""
    survive = 1-path.hazard
    out = np.zeros((quarters, 3))
    for t in range(quarters):
        out[t] = survive**t*path.outcomes[t]
        for switch in range(1, t+1):
            out[t] += survive**(switch-1)*path.hazard*path.branches[switch-1, t-switch]
    return out


def make_figures(root: Path, frame: pd.DataFrame, paths: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    colors = {"current": "#34495e", "rolling": "#c06a2b", "geometric": "#00828b"}
    labels = {"current": "Current inflation", "rolling": "Rolling 13", "geometric": "Bounded fading"}
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7), sharey="row", constrained_layout=True)
    for col, inheritance in enumerate(("actual", "shadow")):
        for kind, sub in frame[frame.inheritance == inheritance].groupby("kind", sort=False):
            axes[0, col].plot(100*(1-sub.hazard)**8, sub.expected_loss, "o-", color=colors[kind], label=labels[kind])
            axes[1, col].plot(100*(1-sub.hazard)**8, sub.initial_gap, "o-", color=colors[kind])
        axes[0, col].set_title(f"Inherit {inheritance} rate")
        axes[1, col].set_xlabel("Probability the rule survives two years (%)")
        axes[0, col].invert_xaxis()
        axes[1, col].invert_xaxis()
    axes[0, 0].set_ylabel("Expected 80-quarter stabilization loss")
    axes[1, 0].set_ylabel("Initial output gap (%)")
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Policy memory loses force when its continuation is uncertain\nSame severe downturn and fixed gains; fallback is current inflation / actual rate")
    for ext in ("pdf", "png"):
        fig.savefig(root/f"figures/eolie_credibility_sensitivity.{ext}", dpi=180)
    plt.close(fig)
    fig, axes = plt.subplots(3, 2, figsize=(10.5, 8), sharey="row", constrained_layout=True)
    for col, inheritance in enumerate(("actual", "shadow")):
        for hazard, style in ((0., "-"), (.05, "--"), (.2, ":")):
            sub = paths[(paths.kind == "geometric") & (paths.inheritance == inheritance)
                        & np.isclose(paths.hazard, hazard) & (paths.quarter < 40)]
            for row, key in enumerate(("inflation", "gap", "nominal_rate")):
                axes[row, col].plot(sub.quarter, sub[key], style,
                                   label=f"{100*hazard:g}% quarterly hazard")
        axes[0, col].set_title(f"Bounded fading: {inheritance} inheritance")
        axes[2, col].set_xlabel("Quarters after initial shock")
    axes[0, 0].set_ylabel("Inflation (annualized pp)")
    axes[1, 0].set_ylabel("Output gap (%)")
    axes[2, 0].set_ylabel("Nominal rate (annualized pp)")
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Even before a promise is abandoned, doubt changes the recession\nPaths conditional on the announced rule surviving; expectations include abandonment")
    for ext in ("pdf", "png"):
        fig.savefig(root/f"figures/eolie_credibility_paths.{ext}", dpi=180)
    plt.close(fig)


def run(root: Path, hazards: list[float] | None = None, horizon: int = 160,
        check_horizon: bool = True) -> dict[str, Any]:
    """Run the fixed-policy severe-downturn credibility experiment."""
    policy_file = root/"results/eolie_memory_design_selected.json"
    selected = json.loads(policy_file.read_text())["practical_selected"]
    keys = ("kind", "rho", "k_pi", "k_x", "window", "decay")
    policies = [{k: q[k] for k in keys} for q in selected]
    fallback = next(q for q in policies if q["kind"] == "current")
    hazards = [0., .01, .025, .05, .1, .2, .3, .5, 1.] if hazards is None else hazards
    rows, checks, path_rows = [], [], []
    for q in policies:
        for inheritance in ("actual", "shadow"):
            for hazard in hazards:
                engine = CredibilityEngine(q, fallback, inheritance=inheritance,
                                           hazard=hazard, horizon=horizon)
                sol = engine.solve()
                row = {"kind": q["kind"], "inheritance": inheritance, "hazard": hazard,
                       "status": sol.status, "iterations": sol.iterations, **sol.diagnostics}
                if sol.status == "converged":
                    row.update(metrics(sol))
                    mean = expected_path(sol)*SCALE
                    for t, y in enumerate(sol.outcomes[:80]*SCALE):
                        meaningful_survival = hazard < 1 or t == 0
                        path_rows.append({"kind": q["kind"], "inheritance": inheritance,
                            "hazard": hazard, "quarter": t,
                            "inflation": y[0] if meaningful_survival else np.nan,
                            "gap": y[1] if meaningful_survival else np.nan,
                            "nominal_rate": y[2]-400*sol.floor if meaningful_survival else np.nan,
                            "expected_inflation": mean[t, 0], "expected_gap": mean[t, 1],
                            "expected_nominal_rate": mean[t, 2]-400*sol.floor,
                            "conditional_expected_next_inflation": (
                                sol.expected_next[t, 0]*400 if meaningful_survival else np.nan),
                            "shadow_rate": (sol.notional_rate[t]*400-400*sol.floor
                                            if meaningful_survival else np.nan)})
                rows.append(row)
                print(f"{q['kind']} {inheritance} hazard={hazard}: {sol.status}", flush=True)
                if check_horizon and hazard in (0., .05, .2, .5, 1.):
                    other = CredibilityEngine(q, fallback, inheritance=inheritance,
                                              hazard=hazard, horizon=2*horizon).solve()
                    check = {"kind": q["kind"], "inheritance": inheritance, "hazard": hazard,
                             "status_base": sol.status, "status_doubled": other.status}
                    if sol.status == other.status == "converged":
                        check["survival_first80_max_difference_pp"] = float(np.max(
                            abs(sol.outcomes[:80]-other.outcomes[:80])*SCALE))
                        check["branch_first80_max_difference_pp"] = float(np.max(
                            abs(sol.branches[:80, :80]-other.branches[:80, :80])*SCALE))
                        check["expected_loss_difference"] = abs(metrics(sol)["expected_loss"]
                                                                 -metrics(other)["expected_loss"])
                    checks.append(check)
    frame, paths = pd.DataFrame(rows), pd.DataFrame(path_rows)
    if "expected_loss" not in frame:
        frame["expected_loss"] = np.nan
    (root/"results").mkdir(exist_ok=True)
    (root/"figures").mkdir(exist_ok=True)
    frame.to_csv(root/"results/eolie_credibility_grid.csv", index=False)
    paths.to_csv(root/"results/eolie_credibility_paths.csv", index=False)
    pd.DataFrame(checks).to_csv(root/"results/eolie_credibility_horizon.csv", index=False)
    comparison_rows = []
    for hazard in hazards:
        at_hazard = frame[np.isclose(frame.hazard, hazard)].set_index(["kind", "inheritance"])
        for kind in ("current", "rolling", "geometric"):
            actual = at_hazard.loc[(kind, "actual"), "expected_loss"]
            shadow = at_hazard.loc[(kind, "shadow"), "expected_loss"]
            comparison_rows.append({"kind": kind, "hazard": hazard,
                "shadow_gain_over_actual_percent": 100*(1-shadow/actual)})
        for inheritance in ("actual", "shadow"):
            current = at_hazard.loc[("current", inheritance), "expected_loss"]
            rolling = at_hazard.loc[("rolling", inheritance), "expected_loss"]
            fading = at_hazard.loc[("geometric", inheritance), "expected_loss"]
            baseline = at_hazard.loc[("current", "actual"), "expected_loss"]
            comparison_rows.append({"kind": "memory_comparison", "inheritance": inheritance,
                "hazard": hazard, "fading_gain_over_current_percent": 100*(1-fading/current),
                "fading_gain_over_rolling_percent": 100*(1-fading/rolling),
                "fading_gain_over_common_fallback_percent": 100*(1-fading/baseline)})
    comparisons = pd.DataFrame(comparison_rows)
    comparisons.to_csv(root/"results/eolie_credibility_comparisons.csv", index=False)
    records_json = frame.to_json(orient="records", double_precision=15)
    comparisons_json = comparisons.to_json(orient="records", double_precision=15)
    assert isinstance(records_json, str) and isinstance(comparisons_json, str)
    summary = {
        "policy_source": str(policy_file.relative_to(root)),
        "policy_source_sha256": hashlib.sha256(policy_file.read_bytes()).hexdigest(),
        "source_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "selected": policies, "fallback": fallback,
        "hazards": hazards, "depth": 8., "persistence": .95,
        "solve_horizon": horizon, "scoring_quarters": 80,
        "switch_timing": "Announced rule active at t=0; independent permanent abandonment between quarters.",
        "fallback_reset": "Physical AR states persist; actual implemented rate inherited; inflation/shadow ledgers discarded.",
        "metric_definition": "Expected loss is expectation of realized sum of squares, not loss of average path. Expected trough averages realized troughs. Contraction duration counts quarters with gap below -0.1 percent.",
        "equilibria": len(frame), "failures": int((frame.status != "converged").sum()),
        "maximum_direct_residual": float(frame[[k for k in frame if k.endswith("residual")]].max().max()),
        "maximum_horizon_survival_difference_pp": max((c.get("survival_first80_max_difference_pp", 0) for c in checks), default=0),
        "maximum_horizon_branch_difference_pp": max((c.get("branch_first80_max_difference_pp", 0) for c in checks), default=0),
        "results": json.loads(records_json), "comparisons": json.loads(comparisons_json),
        "horizon_checks": checks,
        "unit_hazard_note": "Survival-path metrics after t=0 are undefined at hazard one. Expected realized metrics remain defined: switch at t=1 is certain.",
        "source_urls": ["https://www.federalreserve.gov/pubs/ifdp/2010/1001/ifdp1001.htm",
                        "https://www.bankofengland.co.uk/-/media/boe/files/speech/2022/march/reliable-partners-ben-broadbent-technical-appendix.pdf"],
    }
    (root/"results/eolie_credibility_summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    if not paths.empty:
        make_figures(root, frame, paths)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--horizon", type=int, default=160)
    parser.add_argument("--skip-horizon-check", action="store_true")
    args = parser.parse_args()
    run(args.root.resolve(), horizon=args.horizon, check_horizon=not args.skip_horizon_check)


if __name__ == "__main__":
    main()
