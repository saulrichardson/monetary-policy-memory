"""E4: severe-recession episodes at the rate floor under hybrid beliefs.

This ports the baseline shadow-floor experiment (``eolie.shadow_floor``) to
the hybrid-beliefs economy. A natural-rate decline of ``depth`` annualized
percentage points, AR(1) with ``persistence``, hits at quarter 0. The policy
rate cannot fall below ``log(beta)`` (zero in levels). Under ``actual``
inheritance the rule inherits the implemented rate. Under ``shadow`` it
inherits the notional rate, preserving unimplemented cuts.

The path is perfect foresight after impact. Model-consistent agents
anticipate the floor, and learners extrapolate realized outcomes with
initial beliefs at steady state. The stacked solution, terminal graph and
regime iteration follow ``eolie.shadow_floor.FloorEngine``.

The equation checks are independent of the stacked system. They evaluate
BGR's infinite-horizon IS curve (11) using forward sums along the path plus
the stable tail, the Phillips curve (10), the policy max rule and inheritance,
and learner beliefs rebuilt from realized outcomes.

Run: ``uv run python -m communication_beliefs.episodes``
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

import numpy as np
import pandas as pd
from scipy.linalg import ordqz
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import splu

from eolie.model import Params, coefficients
from eolie.shadow_floor import ShadowPath, metrics

from .experiments import OUT
from .model import Beliefs, Rule, matrices


class HybridFloorEngine:
    """Floor-constrained transitions for one belief setting and memory rule."""

    def __init__(self, beliefs: Beliefs, rule: Rule, persistence: float = 0.95,
                 inheritance: str = "actual", horizon: int = 160,
                 params: Params = Params(), floor: float | None = None) -> None:
        if inheritance not in {"actual", "shadow"}:
            raise ValueError("inheritance must be actual or shadow")
        if not 0 <= persistence < 1 or horizon < 80:
            raise ValueError("Require stable persistence and at least 80 quarters")
        self.beliefs, self.rule, self.params = beliefs, rule, params
        self.persistence, self.inheritance, self.horizon = persistence, inheritance, horizon
        self.floor = float(np.log(params.beta) if floor is None else floor)
        n0, m0, names = matrices(beliefs, rule, params)
        old_ns = len(names)
        ns, nw = old_ns + 1, old_ns + 4
        take = np.r_[np.arange(old_ns), np.arange(old_ns + 1, nw)]
        n = np.zeros((nw, nw))
        m = np.zeros_like(n)
        n[np.ix_(take, take)] = n0
        m[np.ix_(take, take)] = m0
        n[old_ns, old_ns] = persistence
        m[old_ns, old_ns] = 1
        n[ns, old_ns] = -1  # natural-rate disturbance enters the (a-scaled) IS row
        if inheritance == "shadow":
            n[3] = -n[-1]
            n[3, -1] += 1
        _, _, aa, bb, _, z = ordqz(n, m, sort="iuc", output="complex")
        roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
        if np.sum(abs(roots) < 1 - 1e-9) != ns:
            raise ValueError("Rule lacks a unique stable unconstrained tail")
        f = np.linalg.solve(z[:ns, :ns].T, z[ns:, :ns].T).T
        if np.max(abs(f.imag)) > 1e-8:
            raise ValueError("Complex stable graph")
        self.f = f.real
        graph = np.vstack([np.eye(ns), self.f])
        self.transition = n[:ns] @ graph
        self.graph_error = float(np.max(abs(n @ graph - m @ graph @ self.transition)))
        self.n, self.m, self.ns, self.nw = n, m, ns, nw
        self.names: tuple[str, ...] = (*names, "natural_rate")
        self.natural_index = old_ns
        self.learner_index = {k: names.index(k) for k in
                              ("learner_inflation", "learner_output_gap", "learner_rate")}
        stacked = lil_matrix((horizon * nw, horizon * nw))
        for t in range(horizon):
            j = t * nw
            stacked[j:j + ns, j:j + ns] = np.eye(ns)
            if t:
                stacked[j:j + ns, j - nw:j] = -n[:ns]
            stacked[j + ns:j + nw, j:j + nw] = n[ns:]
            if t + 1 < horizon:
                stacked[j + ns:j + nw, j + nw:j + 2 * nw] = -m[ns:]
            else:
                stacked[j + ns:j + nw, j:j + nw] -= m[ns:] @ graph @ n[:ns]
        self.base = stacked.tocsr()
        self.factors: dict[bytes, Any] = {}

    def _factor(self, active: np.ndarray) -> Any:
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

    def solve(self, depth: float, *, max_iterations: int = 250,
              tolerance: float = 1e-10) -> ShadowPath:
        ns, nw, horizon = self.ns, self.nw, self.horizon
        initial = np.zeros(ns)
        initial[self.natural_index] = -depth / 400
        rhs = np.zeros(nw * horizon)
        rhs[:ns] = initial
        active = np.zeros(horizon, dtype=bool)
        seen: set[bytes] = set()
        status, path = "iteration_limit", np.zeros((horizon, nw))
        notional = np.zeros(horizon)
        iteration = 0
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
        return self._package(path, active, notional, initial, status, iteration, tolerance)

    def solve_mask(self, depth: float, active: np.ndarray,
                   tolerance: float = 1e-10) -> ShadowPath:
        """Package the path for a given binding set, with the same checks as ``solve``.

        Status is ``converged`` only if the notional rate is below the floor
        exactly on ``active`` (a self-consistent regime), the stable tail never
        rebinds and every equation residual is below 1e-8.
        """
        active = np.asarray(active, dtype=bool)
        initial = np.zeros(self.ns)
        initial[self.natural_index] = -depth / 400
        path = self.path_for_mask(depth, active)
        notional = path[:, -1] - path @ self.n[-1]
        consistent = np.array_equal(notional < self.floor - tolerance, active)
        return self._package(path, active, notional, initial,
                             "converged" if consistent else "inconsistent_mask", 1, tolerance)

    def _package(self, path: np.ndarray, active: np.ndarray, notional: np.ndarray,
                 initial: np.ndarray, status: str, iteration: int,
                 tolerance: float) -> ShadowPath:
        ns = self.ns
        states = path[:, :ns]
        outcomes = path[:, [ns + 1, ns, ns + 2]]
        next_state = self.n[:ns] @ path[-1]
        next_outcome = (self.f @ next_state)[[1, 0, 2]]
        errors = self._diagnostics(path, notional, next_state, initial)
        tail_minimum = np.inf
        s = next_state.copy()
        for _ in range(2000):
            tail_minimum = min(tail_minimum, float((self.f @ s)[2]))
            s = self.transition @ s
        if status == "converged" and tail_minimum < self.floor - tolerance:
            status = "terminal_rebind"
        if status == "converged" and max(errors.values()) > 1e-8:
            status = "residual_failure"
        errors["tail_minimum_rate"] = tail_minimum
        errors["last_binding_quarter"] = float(np.flatnonzero(active)[-1]) if active.any() else -1
        return ShadowPath(outcomes, states, notional, outcomes[:, 2] <= self.floor + tolerance,
                          status, iteration, errors, next_outcome, self.floor, self.inheritance)

    def path_for_mask(self, depth: float, active: np.ndarray) -> np.ndarray:
        """Stacked solution with the floor imposed exactly on ``active`` quarters."""
        nw = self.nw
        rhs = np.zeros(nw * self.horizon)
        rhs[self.natural_index] = -depth / 400
        rhs[np.flatnonzero(active) * nw + nw - 1] = self.floor
        return self._factor(active).solve(rhs).reshape(self.horizon, nw)

    def spell_search(self, depth: float, max_start: int = 8, max_end: int = 120,
                     tolerance: float = 1e-10) -> list[tuple[int, int]]:
        """All single binding spells [s, e) that are self-consistent.

        Consistency: the notional rate is below the floor exactly on the spell.
        Returning more than one spell indicates multiple floor equilibria within
        this class; returning none indicates none with a single spell.
        """
        found = []
        for start in range(max_start + 1):
            for end in range(start, max_end + 1):
                active = np.zeros(self.horizon, dtype=bool)
                active[start:end] = True
                path = self.path_for_mask(depth, active)
                notional = path[:, -1] - path @ self.n[-1]
                if np.array_equal(notional < self.floor - tolerance, active):
                    found.append((start, end))
        return found

    def _diagnostics(self, path: np.ndarray, notional: np.ndarray, next_state: np.ndarray,
                     initial: np.ndarray) -> dict[str, float]:
        p, b, r = self.params, self.beliefs, self.rule
        c = coefficients(p)
        a, beta = c["a"], p.beta
        ns = self.ns
        st = path[:, :ns]
        x, pi, i = path[:, ns], path[:, ns + 1], path[:, ns + 2]
        H = len(x)
        # Learner beliefs rebuilt from outcomes, starting at steady state.
        omega = {k: np.zeros(H + 1) for k in ("pi", "x", "i")}
        for t in range(H):
            for k, z in (("pi", pi), ("x", x), ("i", i)):
                omega[k][t + 1] = b.rho_b * (1 - b.gain) * omega[k][t] + b.rho_b * b.gain * z[t]
        li = self.learner_index
        learner_err = max(
            float(np.max(abs(st[:, li["learner_inflation"]] - omega["pi"][:H]))),
            float(np.max(abs(st[:, li["learner_output_gap"]] - omega["x"][:H]))),
            float(np.max(abs(st[:, li["learner_rate"]] - omega["i"][:H]))),
        )
        # Discounted forward sums A_t = sum_{k>=0} beta^k z_{t+k}, tail from the graph.
        inv = np.linalg.inv(np.eye(ns) - beta * self.transition)
        rn = c["natural_rate_z"] * st[:, 0] + c["natural_rate_g"] * st[:, 1] + st[:, self.natural_index]
        rn_row = np.zeros(ns)
        rn_row[0], rn_row[1], rn_row[self.natural_index] = (
            c["natural_rate_z"], c["natural_rate_g"], 1.0)

        def forward(z: np.ndarray, tail: float) -> np.ndarray:
            out = np.zeros(H + 1)
            out[H] = tail
            for t in range(H - 1, -1, -1):
                out[t] = z[t] + beta * out[t + 1]
            return out

        tails = self.f @ inv @ next_state
        Ax, Ap, Ai = forward(x, tails[0]), forward(pi, tails[1]), forward(i, tails[2])
        Arn = forward(rn, float(rn_row @ inv @ next_state))
        cb = b.rho_b / (1 - beta * b.rho_b)
        hat_x = b.lam * Ax[1:] + (1 - b.lam) * cb * omega["x"][:H]
        hat_p = b.lam * Ap[1:] + (1 - b.lam) * cb * omega["pi"][:H]
        hat_i = i + b.lam_i * beta * Ai[1:] + (1 - b.lam_i) * beta * cb * omega["i"][:H]
        is_res = x - ((1 - beta) * hat_x - (hat_i - hat_p - Arn[:H]) / a)
        pi_next = np.r_[pi[1:], (self.f @ next_state)[1]]
        pc_res = (pi - b.lam * beta * pi_next - (1 - b.lam) * beta * b.rho_b * omega["pi"][:H]
                  - c["kappa"] * x - c["markup_loading"] * st[:, 2])
        if r.kind == "current":
            signal = pi
        elif r.kind == "rolling":
            signal = (pi + st[:, 4:4 + r.window - 1].sum(axis=1)) / r.window
        elif r.kind == "geometric":
            signal = (1 - r.decay) * pi + r.decay * st[:, 4]
        else:
            signal = pi + r.decay * st[:, 4]
        desired = r.rho * st[:, 3] + r.k_pi * signal + r.k_x * x
        inherited = i if self.inheritance == "actual" else desired
        return {
            "infinite_horizon_is_residual": float(np.max(abs(is_res))),
            "phillips_residual": float(np.max(abs(pc_res))),
            "learner_state_residual": learner_err,
            "rule_residual": float(np.max(abs(i - np.maximum(self.floor, desired)))),
            "notional_residual": float(np.max(abs(notional - desired))),
            "inheritance_residual": float(np.max(abs(st[1:, 3] - inherited[:-1]))),
            "state_transition_residual": float(np.max(abs(st[1:] - path[:-1] @ self.n[:ns].T))),
            "initial_state_residual": float(np.max(abs(st[0] - initial))),
            "stable_graph_residual": self.graph_error,
        }


def _rule(row: pd.Series) -> Rule:
    kind = str(row["kind"])
    return Rule(kind, float(row["rho"]), float(row["k_pi"]), float(row["k_x"]), 13,
                float(row["decay"]) if kind == "accumulator" else 11 / 13)


def run_e4(gain: float = 0.08, depths: tuple[float, ...] = (6.0, 8.0),
           persistence: float = 0.95) -> pd.DataFrame:
    """E2-optimal rules at each belief point, scored on floor episodes."""
    e2 = pd.read_csv(OUT / f"e2_retuned_gain{gain:.2f}.csv")
    rows = []
    for lam, lam_i in sorted({(float(a), float(c)) for a, c in zip(e2.lam, e2.lam_i, strict=True)}):
        here = e2[np.isclose(e2.lam, lam) & np.isclose(e2.lam_i, lam_i)]
        b = Beliefs(lam, lam_i, gain, 0.95)
        for _, row in here.iterrows():
            rule = _rule(row)
            for inh in ("actual", "shadow"):
                try:
                    eng = HybridFloorEngine(b, rule, persistence, inh)
                except ValueError as exc:
                    rows.append({"lam": lam, "lam_i": lam_i, "rule": row["rule"],
                                 "inheritance": inh, "status": f"setup: {exc}"})
                    continue
                for depth in depths:
                    sol = eng.solve(depth)
                    rec: dict[str, Any] = {"lam": lam, "lam_i": lam_i, "gain": gain,
                                           "rule": row["rule"], "inheritance": inh,
                                           "depth": depth, "persistence": persistence,
                                           "status": sol.status, **sol.diagnostics,
                                           **{f"rule_{k}": v for k, v in asdict(rule).items()}}
                    if sol.status == "converged":
                        rec.update(metrics(sol))
                    rows.append(rec)
        print(f"E4 lam={lam} lam_i={lam_i} done", flush=True)
    return pd.DataFrame(rows)


BASELINE_POLICIES = "eolie_mechanism_closure.json"
BELIEF_POINTS = ((1.0, 1.0), (0.9, 1.0), (0.8, 1.0), (0.7, 1.0), (0.6, 1.0), (0.5, 1.0),
                 (1.0, 0.8), (1.0, 0.6), (1.0, 0.4), (0.8, 0.8), (0.6, 0.6))


def run_e4_baseline(gain: float = 0.08, depth: float = 8.0,
                    persistence: float = 0.95) -> pd.DataFrame:
    """The baseline floor study's frozen policies under imperfect beliefs."""
    import json

    from .experiments import ROOT

    recs = json.loads((ROOT / "results" / BASELINE_POLICIES).read_text())["selected"]
    names = {"current": "current", "rolling": "rolling (12q)", "geometric": "fading"}
    rows = []
    for lam, lam_i in BELIEF_POINTS:
        b = Beliefs(lam, lam_i, gain, 0.95)
        for q in recs:
            rule = Rule(q["kind"], float(q["rho"]), float(q["k_pi"]), float(q["k_x"]),
                        int(q.get("window", 12)), float(q.get("decay", 11 / 13)))
            for inh in ("actual", "shadow"):
                rec: dict[str, Any] = {"lam": lam, "lam_i": lam_i, "gain": gain,
                                       "rule": names[q["kind"]], "inheritance": inh,
                                       "depth": depth, "persistence": persistence}
                try:
                    sol = HybridFloorEngine(b, rule, persistence, inh).solve(depth)
                except ValueError as exc:
                    rows.append({**rec, "status": f"setup: {exc}"})
                    continue
                rec.update({"status": sol.status, **sol.diagnostics})
                if sol.status == "converged":
                    rec.update(metrics(sol))
                rows.append(rec)
        print(f"E4-baseline lam={lam} lam_i={lam_i} done", flush=True)
    return pd.DataFrame(rows)


def main() -> None:
    for name, fn in (("e4_floor_episodes_gain0.08.csv", run_e4),
                     ("e4_baseline_policies_gain0.08.csv", run_e4_baseline)):
        df = fn()
        df.to_csv(OUT / name, index=False)
        ok = df[df.status == "converged"]
        print(f"{name}: {len(ok)}/{len(df)} converged; max residual "
              f"{ok[[c for c in ok if c.endswith('residual')]].max().max():.2e}")


if __name__ == "__main__":
    main()
