"""E3: doubt about the regime's survival under boundedly rational beliefs.

Each quarter, model-consistent agents assign probability ``h`` to a
permanent switch next quarter from the announced rule to a common fallback
(current-inflation rule). This is the hazard-consistent continuation used by
``eolie.credibility`` (see ``docs/eolie_credibility.md``):

    E_t z_{t+1} = (1-h) z^S_{t+1} + h F_B R w_t,

so in the private equations ``N_lower -= h M_j F_B R`` and
``M_lower *= (1-h)``. ``R`` maps the surviving full vector ``w_t`` to the
fallback's predetermined state next quarter:

- physical shocks continue;
- the *implemented* rate is inherited;
- learner states ``w^pi, w^x, w^i`` are carried over, because learners do not
  reset their beliefs when the regime changes;
- the announced rule's extra memory ledgers are discarded.

The resulting stationary law describes the economy *conditional on survival*
under perpetual doubt: the cost of doubt alone. No switch actually occurs
on this path.

Learners' forecasts do not depend on the regime. Doubt therefore acts only
through the model-consistent weights ``lam`` and ``lam_i``. The
quasi-differenced IS row remains valid because the law of iterated
expectations holds under the regime-mixture measure.

Run: ``uv run python -m communication_beliefs.doubt``
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.linalg import ordqz, solve_discrete_lyapunov

from eolie.model import Params, Policy, Solution, moments

from .experiments import OUT
from .model import LEARNER_STATES, Beliefs, Rule, matrices, solve

BASELINE_STATES = ("productivity", "spending", "markup", "lag_rate")


def reset_map(names_s: tuple[str, ...], N_s: np.ndarray,
              names_b: tuple[str, ...]) -> np.ndarray:
    """Expected fallback state at t+1 as a linear map of surviving ``w_t``."""
    R = np.zeros((len(names_b), N_s.shape[1]))
    for i, name in enumerate(names_b):
        if name not in BASELINE_STATES + LEARNER_STATES:
            raise ValueError(f"Fallback state {name} has no inheritance rule")
        R[i] = N_s[names_s.index(name)]
    return R


def solve_doubt(beliefs: Beliefs, rule: Rule, fallback: Rule, hazard: float,
                p: Params = Params()) -> Solution:
    """Stationary surviving equilibrium under a perceived switching hazard."""
    if fallback.kind != "current":
        raise ValueError("The common fallback must use current inflation")
    if not 0 <= hazard < 1:
        raise ValueError("hazard must lie in [0, 1)")
    N, M, names = matrices(beliefs, rule, p)
    ns = len(names)
    fb = solve(beliefs, fallback, p)
    R = reset_map(names, N, fb.state_names)
    mj = M[ns:, ns:]
    N = N.copy()
    M = M.copy()
    N[ns:] -= hazard * mj @ fb.F @ R
    M[ns:] *= 1 - hazard
    _, _, aa, bb, _, Z = ordqz(N, M, sort="iuc", output="complex")
    roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
    stable = int(np.sum(abs(roots) < 1 - 1e-9))
    if stable != ns:
        raise ValueError(f"{stable} stable roots; expected {ns}")
    F = np.linalg.solve(Z[:ns, :ns].T, Z[ns:, :ns].T).T
    if np.max(abs(F.imag)) > 1e-8:
        raise ValueError("Nonreal solution graph")
    F = F.real
    T = N[:ns, :ns] + N[:ns, ns:] @ F
    B = np.zeros((ns, 3))
    B[:3] = np.diag([p.sd_z, p.sd_g, p.sd_m])
    cov = solve_discrete_lyapunov(T, B @ B.T)
    graph = np.vstack([np.eye(ns), F])
    residual = float(np.max(abs(N @ graph - M @ graph @ T)))
    return Solution(p, Policy(rho=0.0, phi_pi=np.nan, phi_x=np.nan), T, B, F[[1, 0, 2]], cov,
                    F, residual, float(max(abs(np.linalg.eigvals(T)))), stable,
                    float(np.linalg.cond(Z[:ns, :ns])), names)


def expectation_residual(beliefs: Beliefs, rule: Rule, fallback: Rule, hazard: float,
                         p: Params = Params(), seed: int = 0, *,
                         rng: np.random.Generator | None = None) -> float:
    """Independent check of the mixture expectations in the private equations.

    Rebuilds E_t[x, pi, i]_{t+1} = (1-h) F_S T_S w + h F_B R w from the solved
    graphs. It then evaluates the *unmodified* private rows with those
    expectations at random states.
    """
    s = solve_doubt(beliefs, rule, fallback, hazard, p)
    fb = solve(beliefs, fallback, p)
    N, M, names = matrices(beliefs, rule, p)
    ns = len(names)
    R = reset_map(names, N, fb.state_names)
    if rng is None:
        rng = np.random.default_rng(seed)
    worst = 0.0
    for _ in range(10):
        st = rng.normal(size=ns)
        w = np.concatenate([st, s.F @ st])
        nxt = (1 - hazard) * (s.F @ (s.T @ st)) + hazard * (fb.F @ (R @ w))
        lhs = N[ns:ns + 2] @ w
        rhs = M[ns:ns + 2, ns:] @ nxt
        worst = max(worst, float(np.max(abs(lhs - rhs))))
    return worst


E3_POINTS = ((1.0, 1.0), (0.8, 1.0), (0.6, 1.0), (1.0, 0.6), (0.8, 0.8))
HAZARDS = (0.0, 0.01, 0.025, 0.05, 0.10, 0.20)


def _rule_from_row(row: pd.Series) -> Rule:
    kind = str(row["kind"])
    return Rule(kind, float(row["rho"]), float(row["k_pi"]), float(row["k_x"]), 13,
                float(row["decay"]) if kind == "accumulator" else 11 / 13)


def run_e3(gain: float = 0.08) -> pd.DataFrame:
    """Frozen E2-optimal rules (at h = 0) evaluated under rising doubt."""
    e2 = pd.read_csv(OUT / f"e2_retuned_gain{gain:.2f}.csv")
    rows = []
    for lam, lam_i in E3_POINTS:
        b = Beliefs(lam, lam_i, gain, 0.95)
        here = e2[(np.isclose(e2.lam, lam)) & (np.isclose(e2.lam_i, lam_i))].set_index("rule")
        fallback = _rule_from_row(here.loc["current"])
        for name, row in here.iterrows():
            rule = _rule_from_row(row)
            for h in HAZARDS:
                try:
                    m = moments(solve_doubt(b, rule, fallback, h))
                except ValueError:
                    m = {"loss": np.nan}
                rows.append({"lam": lam, "lam_i": lam_i, "gain": gain, "rule": name,
                             "hazard": h, **m})
    df = pd.DataFrame(rows)
    cur = df[df.rule == "current"].set_index(["lam", "lam_i", "hazard"])["loss"]
    df = df.join(cur.rename("current_loss"), on=["lam", "lam_i", "hazard"])
    df["gain_vs_current_pct"] = 100 * (df["loss"] / df["current_loss"] - 1)
    return df


def main() -> None:
    df = run_e3()
    df.to_csv(OUT / "e3_doubt_gain0.08.csv", index=False)
    print(df.pivot_table(index=["lam", "lam_i", "hazard"], columns="rule",
                         values="gain_vs_current_pct").round(2).to_string())


if __name__ == "__main__":
    main()


def breakeven_hazard(beliefs: Beliefs, rule: Rule, fallback: Rule,
                     hi: float = 0.6) -> float:
    """Smallest h at which ``rule`` stops beating the fallback (NaN if none <= hi)."""
    from scipy.optimize import brentq

    base = moments(solve_doubt(beliefs, fallback, fallback, 0.0))["loss"]

    def f(h: float) -> float:
        return moments(solve_doubt(beliefs, rule, fallback, h))["loss"] - base

    grid = np.linspace(0, hi, 25)
    vals = [f(h) for h in grid]
    for (a, fa), (b, fb) in zip(zip(grid, vals), zip(grid[1:], vals[1:]), strict=False):
        if fa < 0 <= fb:
            return float(brentq(f, a, b, xtol=1e-6))
    return float("nan")
