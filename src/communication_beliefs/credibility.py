"""E5: regime abandonment inside rate-floor episodes, under hybrid beliefs.

This ports ``eolie.credibility.CredibilityEngine`` to the hybrid economy. A
surviving announced rule switches permanently, with probability ``hazard``
between quarters, to a common current-inflation fallback with actual-rate
inheritance. Every switch date has its own floor-constrained fallback
branch. Model-consistent expectations average the surviving successor and
the branch beginning next quarter. The baseline's tree solve, terminal
hazard graph and expected-loss scoring are reused unchanged.

The change is at the switch. The reset map carries **learner states** into
the fallback (learners do not reset their beliefs), alongside physical
shocks, the natural-rate disturbance and the implemented rate. Memory
ledgers and shadow-rate cuts are discarded, as in the baseline.

Checks replace the baseline's rational-expectations formulas:

- surviving-path private equations, with mixture expectations and learner
  states rebuilt from realized outcomes;
- fallback-branch private equations and learner continuity from the switch;
- max rule, inheritance, transitions, the reset, and the hazard tail graph.

Run: ``uv run python -m communication_beliefs.credibility``
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
from scipy.linalg import ordqz

from eolie.credibility import CredibilityEngine, metrics
from eolie.model import Params, coefficients

from .episodes import HybridFloorEngine
from .experiments import OUT, ROOT
from .model import Beliefs, Rule

CARRIED = ("productivity", "spending", "markup", "learner_inflation", "learner_output_gap",
           "learner_rate", "natural_rate")


class HybridCredibilityEngine(CredibilityEngine):
    """Survival spine plus absorbing fallback branches under hybrid beliefs."""

    def __init__(self, beliefs: Beliefs, rule: Rule, fallback: Rule,
                 persistence: float = 0.95, inheritance: str = "actual",
                 hazard: float = 0.05, horizon: int = 160,
                 params: Params = Params(), floor: float | None = None) -> None:
        if not 0 <= hazard <= 1:
            raise ValueError("hazard must lie in [0,1]")
        if fallback.kind != "current":
            raise ValueError("The common fallback must use current inflation")
        self.beliefs, self.rule, self.fallback_rule = beliefs, rule, fallback
        self.hs = HybridFloorEngine(beliefs, rule, persistence, inheritance, horizon, params, floor)
        self.hb = HybridFloorEngine(beliefs, fallback, persistence, "actual", horizon, params, floor)
        self.s, self.b = self.hs, self.hb
        self.hazard, self.horizon = float(hazard), horizon
        self.inheritance = inheritance
        self.policy = {"kind": rule.kind}
        self.fallback = {"kind": fallback.kind}
        self.floor, self.params = self.s.floor, params
        reset = np.zeros((self.b.ns, self.s.nw))
        for k, name in enumerate(self.hb.names):
            if name == "lag_rate":
                reset[k, -1] = 1.0  # implemented rate
            elif name in CARRIED:
                reset[k] = self.hs.n[self.hs.names.index(name)]
            else:
                raise ValueError(f"No inheritance rule for fallback state {name}")
        self.reset = reset
        self.mj = self.s.m[self.s.ns:, self.s.ns:]
        n, m = self.s.n.copy(), self.s.m.copy()
        n[self.s.ns:] -= hazard * self.mj @ self.b.f @ reset
        m[self.s.ns:] *= 1 - hazard
        _, _, aa, bb, _, z = ordqz(n, m, sort="iuc", output="complex")
        roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
        if np.sum(abs(roots) < 1 - 1e-9) != self.s.ns:
            raise ValueError("No unique stable hazard-consistent continuation")
        f = np.linalg.solve(z[:self.s.ns, :self.s.ns].T, z[self.s.ns:, :self.s.ns].T).T
        if np.max(abs(f.imag)) > 1e-8:
            raise ValueError("Complex credibility graph")
        self.f = f.real
        self.graph = np.vstack([np.eye(self.s.ns), self.f])
        self.transition = self.s.n[:self.s.ns] @ self.graph
        self.graph_error = float(np.max(abs(n @ self.graph - m @ self.graph @ self.transition)))
        self.affines: dict[bytes, tuple[np.ndarray, np.ndarray]] = {}

    # ------------------------------------------------------------------ checks
    def _private(self, eng: HybridFloorEngine, w: np.ndarray, future: np.ndarray,
                 omega_prev: dict[str, np.ndarray], omega_now: dict[str, np.ndarray]
                 ) -> np.ndarray:
        """Hybrid IS (a-scaled) and Phillips residuals along a path.

        ``future`` holds E_t[pi, x, i]_{t+1}. Learner states are supplied from
        an independent recursion on outcomes, not read from the solution.
        """
        p, b = self.params, self.beliefs
        c = coefficients(p)
        a, beta = c["a"], p.beta
        cb = b.rho_b / (1 - beta * b.rho_b)
        ns = eng.ns
        x, pi, i = w[..., ns], w[..., ns + 1], w[..., ns + 2]
        rn = (c["natural_rate_z"] * w[..., 0] + c["natural_rate_g"] * w[..., 1]
              + w[..., eng.natural_index])
        d = {k: omega_prev[k] - beta * omega_now[k] for k in omega_prev}
        is_res = (a * x + i - rn - a * (beta + (1 - beta) * b.lam) * future[..., 1]
                  - b.lam * future[..., 0] - (1 - b.lam_i) * beta * future[..., 2]
                  - a * (1 - b.lam) * (1 - beta) * cb * d["x"] - (1 - b.lam) * cb * d["pi"]
                  + (1 - b.lam_i) * beta * cb * d["i"])
        pc_res = (pi - b.lam * beta * future[..., 0]
                  - (1 - b.lam) * beta * b.rho_b * omega_prev["pi"]
                  - c["kappa"] * x - c["markup_loading"] * w[..., 2])
        return np.stack([is_res, pc_res], axis=-1)

    def _learners(self, w: np.ndarray, eng: HybridFloorEngine,
                  start: dict[str, float]) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
        b = self.beliefs
        ns = eng.ns
        series = {"pi": w[:, ns + 1], "x": w[:, ns], "i": w[:, ns + 2]}
        prev, now = {}, {}
        for k, z in series.items():
            o = np.zeros(len(z) + 1)
            o[0] = start[k]
            for t in range(len(z)):
                o[t + 1] = b.rho_b * (1 - b.gain) * o[t] + b.rho_b * b.gain * z[t]
            prev[k], now[k] = o[:-1], o[1:]
        return prev, now

    def _diagnostics(self, path: np.ndarray, branches: np.ndarray, future: np.ndarray,
                     initial: np.ndarray) -> dict[str, float]:
        s, bq, ns, bns = self.hs, self.hb, self.hs.ns, self.hb.ns
        idx = s.learner_index
        sprev, snow = self._learners(path, s, {"pi": 0.0, "x": 0.0, "i": 0.0})
        spine = self._private(s, path, future, sprev, snow)
        learner_err = max(float(np.max(abs(path[:, idx[n]] - sprev[k])))
                          for k, n in (("pi", "learner_inflation"), ("x", "learner_output_gap"),
                                       ("i", "learner_rate")))
        desired = path[:, -1] - path @ s.n[-1]
        inherited = path[:, -1] if self.inheritance == "actual" else desired
        bidx = bq.learner_index
        bworst, blearn = 0.0, 0.0
        for t in range(len(branches)):
            br = branches[t]
            start = {"pi": snow["pi"][t], "x": snow["x"][t], "i": snow["i"][t]}
            bprev, bnow = self._learners(br, bq, start)
            nxt = bq.f @ (bq.n[:bns] @ br[-1])
            bfut = np.vstack([br[1:, [bns + 1, bns, bns + 2]], nxt[[1, 0, 2]]])
            bworst = max(bworst, float(np.max(abs(self._private(bq, br, bfut, bprev, bnow)))))
            blearn = max(blearn, max(float(np.max(abs(br[:, bidx[n]] - bprev[k])))
                                     for k, n in (("pi", "learner_inflation"),
                                                  ("x", "learner_output_gap"),
                                                  ("i", "learner_rate"))))
        bdesired = branches[:, :, -1] - branches @ bq.n[-1]
        starts = path @ self.reset.T
        res = {
            "private_equation_residual": float(np.max(abs(spine))),
            "learner_state_residual": learner_err,
            "policy_max_residual": float(np.max(abs(path[:, -1] - np.maximum(self.floor, desired)))),
            "inheritance_residual": float(np.max(abs(path[1:, 3] - inherited[:-1]))),
            "state_transition_residual": float(np.max(abs(path[1:, :ns] - path[:-1] @ s.n[:ns].T))),
            "initial_state_residual": float(np.max(abs(path[0, :ns] - initial))),
            "fallback_private_residual": bworst,
            "fallback_learner_residual": blearn,
            "fallback_max_residual": float(np.max(abs(branches[:, :, -1]
                                                      - np.maximum(self.floor, bdesired)))),
            "fallback_transition_residual": float(np.max(abs(
                branches[:, 1:, :bns] - branches[:, :-1] @ bq.n[:bns].T))),
            "fallback_reset_residual": float(np.max(abs(branches[:, 0, :bns] - starts))),
            "hazard_tail_graph_residual": self.graph_error,
        }
        snext = s.n[:ns] @ path[-1]
        tail_min = np.inf
        tail_starts = []
        for _ in range(400):
            sw = self.graph @ snext
            tail_min = min(tail_min, float(sw[-1]))
            tail_starts.append(self.reset @ sw)
            snext = self.transition @ snext
        tails = np.vstack([branches[:, -1] @ bq.n[:bns].T, np.array(tail_starts)])
        for _ in range(2000):
            tail_min = min(tail_min, float(np.min(tails @ bq.f[2])))
            tails = tails @ bq.transition.T
        res["tail_minimum_rate"] = tail_min
        res["survival_spectral_radius"] = float(max(abs(np.linalg.eigvals(self.transition))))
        return res


def _practical_rules() -> tuple[dict[str, Rule], Rule]:
    sel = json.loads((ROOT / "results" / "eolie_memory_design_selected.json").read_text())
    rules = {}
    for q in sel["practical_selected"]:
        rules[q["kind"]] = Rule(q["kind"], float(q["rho"]), float(q["k_pi"]), float(q["k_x"]),
                                int(q.get("window", 12)), float(q.get("decay") or 0.0))
    return rules, rules["current"]


E5_POINTS = ((1.0, 1.0), (0.9, 1.0), (1.0, 0.9), (0.9, 0.9), (0.8, 1.0), (1.0, 0.8),
             (0.8, 0.8))
E5_HAZARDS = (0.0, 0.025, 0.05, 0.10, 0.20)


def run_e5(depths: tuple[float, ...] = (6.0, 8.0), gain: float = 0.08) -> pd.DataFrame:
    rules, fallback = _practical_rules()
    rows: list[dict[str, Any]] = []
    for (lam, lam_i), depth in ((pt, d) for pt in E5_POINTS for d in depths):
        b = Beliefs(lam, lam_i, gain, 0.95)
        for kind, rule in rules.items():
            for inh in ("actual", "shadow"):
                for h in E5_HAZARDS:
                    rec: dict[str, Any] = {"lam": lam, "lam_i": lam_i, "gain": gain,
                                           "rule": kind, "inheritance": inh, "hazard": h,
                                           "depth": depth}
                    try:
                        sol = HybridCredibilityEngine(b, rule, fallback, inheritance=inh,
                                                      hazard=h).solve(depth)
                    except ValueError as exc:
                        rows.append({**rec, "status": f"setup: {exc}"})
                        continue
                    rec.update({"status": sol.status, **sol.diagnostics})
                    if sol.status == "converged":
                        rec.update(metrics(sol))
                    rows.append(rec)
        print(f"E5 lam={lam} lam_i={lam_i} depth={depth} done", flush=True)
    return pd.DataFrame(rows)


def main() -> None:
    df = run_e5()
    df.to_csv(OUT / "e5_floor_credibility_gain0.08.csv", index=False)
    ok = df[df.status == "converged"]
    print(f"{len(ok)}/{len(df)} converged; max residual "
          f"{ok[[c for c in ok if c.endswith('residual')]].max().max():.2e}")


if __name__ == "__main__":
    main()
