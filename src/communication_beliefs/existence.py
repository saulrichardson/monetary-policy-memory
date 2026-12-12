"""Existence and multiplicity of rate-floor equilibria with any number of spells.

E4 found no perfect-foresight path with a *single* binding spell in some
cases; the regime iteration cycled. This module asks whether a path with any
binding pattern exists, following Holden's (2023) mixed-integer formulation
of the occasionally-binding constraint as a linear complementarity problem.

Write the actual rate as the unconstrained rule plus a non-negative news term,
``i_t = notional_t + y_t``. Because the stacked economy is linear, the rate
path over quarters ``0..T-1`` is ``q + M y``, where ``q`` is the unconstrained
response to the shock and column ``s`` of ``M`` is the response to a unit
``y_s``. An equilibrium is a solution of

    y >= 0,   w = q - floor + M y >= 0,   y'w = 0.

With binaries ``z`` and a bound ``omega``, Holden's problem

    max alpha  s.t.  0 <= alpha (q - floor) + M y <= omega z,
                     0 <= y <= omega (1 - z),  alpha in [0, 1]

has ``alpha* > 0`` exactly when an equilibrium exists (then ``y / alpha*``
solves it); ``z_t = 1`` means the floor is slack at ``t``. Distinct binding
patterns are enumerated with no-good cuts on ``z``; once the problem with all
found patterns cut is infeasible, no other equilibrium exists in the window.
A time limit without proof is reported as inconclusive, never as absence. Every candidate is re-solved by the stacked engine with its binding set
imposed and accepted only if it passes the same consistency, tail and
equation-residual checks as ``HybridFloorEngine.solve``.

Units: rates enter in annualized percentage points (x400) for conditioning.
Quarters ``T..horizon-1`` are left unconstrained; the engine's check then
verifies the floor never binds there or in the stable tail.

Run: ``uv run python -m communication_beliefs.existence``
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix, eye, hstack, vstack

from eolie.shadow_floor import metrics

from .episodes import HybridFloorEngine
from .experiments import OUT

SCALE = 400.0


@dataclass
class LCPResult:
    """Outcome of the any-spell search.

    ``existence`` is ``exists`` (a verified equilibrium is known), ``none``
    (HiGHS proved ``alpha* = 0``) or ``inconclusive`` (time limit).
    ``uniqueness`` is ``unique`` (HiGHS proved no other binding pattern within
    the window), ``multiple`` (another verified pattern found) or
    ``inconclusive``; empty when no equilibrium exists.
    """

    alpha: float
    existence: str
    uniqueness: str = ""
    solutions: list[np.ndarray] = field(default_factory=list)  # binding masks over horizon
    verified: list[bool] = field(default_factory=list)
    bound_hit: bool = False


def lcp_data(eng: HybridFloorEngine, depth: float, T: int) -> tuple[np.ndarray, np.ndarray]:
    """Return ``q - floor`` (T,) and ``M`` (T, T), annualized."""
    nw, H = eng.nw, eng.horizon
    lu = eng._factor(np.zeros(H, dtype=bool))
    rhs = np.zeros((nw * H, T + 1))
    rhs[eng.natural_index, 0] = -depth / 400
    for s in range(T):
        rhs[s * nw + nw - 1, s + 1] = 1.0
    sol = lu.solve(rhs)
    rate = sol[nw - 1::nw][:T]  # rate is the last variable of each period block
    q = SCALE * (rate[:, 0] - eng.floor)
    m = rate[:, 1:]  # unit (annualized) y moves the annualized rate one-for-one
    return q, m


def _model(q: np.ndarray, m: np.ndarray, omega: float, fix_alpha: float | None,
           cuts: list[np.ndarray]) -> tuple[np.ndarray, LinearConstraint | list, Bounds, np.ndarray]:
    T = len(q)
    i_t = eye(T, format="csr")
    zeros = csr_matrix((T, T))
    qa = csr_matrix(q.reshape(-1, 1))
    mm = csr_matrix(m)
    a1 = hstack([qa, mm, zeros])                    # >= 0
    a2 = hstack([qa, mm, -omega * i_t])             # <= 0
    a3 = hstack([csr_matrix((T, 1)), i_t, omega * i_t])  # <= omega
    rows = [a1, a2, a3]
    lb = [np.zeros(T), np.full(T, -np.inf), np.full(T, -np.inf)]
    ub = [np.full(T, np.inf), np.zeros(T), np.full(T, omega)]
    for z in cuts:  # sum_{z=1}(1 - z_j) + sum_{z=0} z_j >= 1
        coef = np.where(z > 0.5, -1.0, 1.0)
        rows.append(csr_matrix(np.r_[np.zeros(1 + T), coef].reshape(1, -1)))
        lb.append(np.array([1.0 - float(np.sum(z > 0.5))]))
        ub.append(np.array([np.inf]))
    cons = LinearConstraint(vstack(rows).tocsr(), np.concatenate(lb), np.concatenate(ub))
    lo = np.r_[0.0 if fix_alpha is None else fix_alpha, np.zeros(2 * T)]
    hi = np.r_[1.0 if fix_alpha is None else fix_alpha, np.full(T, omega), np.ones(T)]
    integrality = np.r_[0, np.zeros(T), np.ones(T)]
    c = np.zeros(1 + 2 * T)
    if fix_alpha is None:
        c[0] = -1.0
    else:
        c[1:1 + T] = 1.0  # among equilibria, smallest total shortfall first
    return c, cons, Bounds(lo, hi), integrality


def _slack_vector(mask: np.ndarray, T: int) -> np.ndarray:
    """Binary ``z`` of a binding mask: ``z = 1`` means the floor is slack."""
    return 1.0 - mask[:T].astype(float)


def lcp_search(eng: HybridFloorEngine, depth: float, T: int = 120, omega: float = 20.0,
               max_solutions: int = 3, time_limit: float = 120.0,
               known: np.ndarray | None = None) -> LCPResult:
    """Existence, then enumeration of distinct verified binding patterns.

    ``known`` is a binding mask already verified (e.g. from the regime
    iteration); it settles existence without the alpha problem. ``omega`` is in
    annualized percentage points; with ``alpha`` free it does not restrict
    existence, and during enumeration ``bound_hit`` flags solutions near it.
    """
    q, m = lcp_data(eng, depth, T)
    opts = {"time_limit": time_limit, "mip_rel_gap": 0.0, "disp": False}
    out = LCPResult(np.nan, "inconclusive")
    if known is not None and eng.solve_mask(depth, known).status == "converged":
        out.alpha, out.existence = 1.0, "exists"
        out.solutions.append(np.asarray(known, dtype=bool))
        out.verified.append(True)
        big = omega
    else:
        c, cons, bounds, integ = _model(q, m, omega, None, [])
        res = milp(c, constraints=cons, bounds=bounds, integrality=integ, options=opts)
        if res.x is not None:
            out.alpha = float(res.x[0])
        if res.status != 0 or res.x is None:
            if res.x is None or out.alpha < 1e-6:  # incumbent alpha ~ 0 proves nothing
                return out
        elif out.alpha < 1e-6:
            out.existence = "none"
            return out
        big = omega / min(out.alpha, 1.0) * 1.01
    cuts = [_slack_vector(s, T) for s in out.solutions]
    while True:
        c, cons, bounds, integ = _model(q, m, big, 1.0, cuts)
        res = milp(c, constraints=cons, bounds=bounds, integrality=integ, options=opts)
        if res.status == 2:  # infeasible: no further pattern within the window
            break
        if res.x is None:
            out.uniqueness = "inconclusive"
            break
        y, z = res.x[1:1 + T], res.x[1 + T:]
        w = q + m @ y
        out.bound_hit |= bool(max(y.max(), w.max()) > 0.95 * big)
        mask = np.zeros(eng.horizon, dtype=bool)
        mask[:T] = y > 1e-6
        if not any(np.array_equal(mask, s) for s in out.solutions):
            out.solutions.append(mask)
            out.verified.append(eng.solve_mask(depth, mask).status == "converged")
        cuts.append(np.round(z))
        if len(cuts) >= max_solutions + 2:  # degenerate z patterns can repeat a mask
            out.uniqueness = "inconclusive"
            break
    if any(out.verified):
        out.existence = "exists"
    if out.existence == "exists" and not out.uniqueness:
        out.uniqueness = "multiple" if sum(out.verified) > 1 else "unique"
    elif sum(out.verified) > 1:
        out.uniqueness = "multiple"
    return out


def spells(mask: np.ndarray) -> list[tuple[int, int]]:
    """Binding spells [start, end) of a mask."""
    d = np.diff(np.r_[0, mask.astype(int), 0])
    return list(zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist(), strict=True))


def _record(eng: HybridFloorEngine, case: pd.Series, time_limit: float) -> dict[str, Any]:
    it = eng.solve(float(case.depth))
    known = it.binding if it.status == "converged" else None
    res = lcp_search(eng, float(case.depth), time_limit=time_limit, known=known)
    rec: dict[str, Any] = {
        "lam": case.lam, "lam_i": case.lam_i, "rule": case.rule,
        "inheritance": case.inheritance, "depth": case.depth,
        "iteration_status": case.status, "rerun_iteration_status": it.status,
        "alpha": res.alpha, "existence": res.existence, "uniqueness": res.uniqueness,
        "n_equilibria_found": len(res.solutions), "n_verified": int(sum(res.verified)),
        "bound_hit": res.bound_hit,
    }
    for j, (mask, ok) in enumerate(zip(res.solutions, res.verified, strict=True)):
        rec[f"eq{j}_spells"] = str(spells(mask))
        rec[f"eq{j}_verified"] = ok
        if ok:
            sol = eng.solve_mask(float(case.depth), mask)
            rec[f"eq{j}_loss"] = metrics(sol)["loss"]
            rec[f"eq{j}_max_residual"] = max(v for k, v in sol.diagnostics.items()
                                             if k.endswith("residual"))
    if case.status == "converged":
        rec["iteration_loss"] = case.loss
    print(f"{case.lam} {case.lam_i} {case.rule} {case.inheritance} {case.depth}: "
          f"{res.existence} {res.uniqueness} alpha={res.alpha:.3g} "
          f"verified={sum(res.verified)}", flush=True)
    return rec


def run_e4_existence(gain: float = 0.08, time_limit: float = 120.0) -> pd.DataFrame:
    """Re-examine every E4 case (E2-optimal rules): existence and multiplicity."""
    from .episodes import _rule
    from .model import Beliefs

    e2 = pd.read_csv(OUT / f"e2_retuned_gain{gain:.2f}.csv")
    e4 = pd.read_csv(OUT / f"e4_floor_episodes_gain{gain:.2f}.csv")
    rows: list[dict[str, Any]] = []
    for _, case in e4.iterrows():
        here = e2[np.isclose(e2.lam, case.lam) & np.isclose(e2.lam_i, case.lam_i)
                  & (e2.rule == case.rule)]
        if len(here) != 1 or str(case.status).startswith("setup"):
            continue
        eng = HybridFloorEngine(Beliefs(case.lam, case.lam_i, gain, 0.95), _rule(here.iloc[0]),
                                float(case.persistence), str(case.inheritance))
        rows.append(_record(eng, case, time_limit))
    return pd.DataFrame(rows)


def run_e4_baseline_existence(gain: float = 0.08, time_limit: float = 120.0) -> pd.DataFrame:
    """The same check for the baseline study's frozen policies (E4 baseline table)."""
    import json

    from .experiments import ROOT
    from .model import Beliefs, Rule

    recs = json.loads((ROOT / "results" / "eolie_mechanism_closure.json").read_text())["selected"]
    names = {"current": "current", "rolling (12q)": "rolling", "fading": "geometric"}
    by_kind = {q["kind"]: q for q in recs}
    e4 = pd.read_csv(OUT / f"e4_baseline_policies_gain{gain:.2f}.csv")
    rows: list[dict[str, Any]] = []
    for _, case in e4.iterrows():
        if str(case.status).startswith("setup"):
            continue
        q = by_kind[names[str(case.rule)]]
        rule = Rule(q["kind"], float(q["rho"]), float(q["k_pi"]), float(q["k_x"]),
                    int(q.get("window", 12)), float(q.get("decay", 11 / 13)))
        eng = HybridFloorEngine(Beliefs(case.lam, case.lam_i, gain, 0.95), rule,
                                float(case.persistence), str(case.inheritance))
        rows.append(_record(eng, case, time_limit))
    return pd.DataFrame(rows)


def main() -> None:
    for name, fn in (("e4_existence_gain0.08.csv", run_e4_existence),
                     ("e4_baseline_existence_gain0.08.csv", run_e4_baseline_existence)):
        df = fn()
        df.to_csv(OUT / name, index=False)
        print(name)
        print(df.groupby(["iteration_status", "existence", "uniqueness"], dropna=False)
              .size().to_string(), flush=True)


if __name__ == "__main__":
    main()
