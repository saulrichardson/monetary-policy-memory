"""Unconstrained Brassil--Gibbs--Ryan (2025) benchmark with simple target criteria.

In BGR's unconstrained case (their Result 1) the central bank offsets demand
shocks exactly, so outcomes depend only on the Phillips curve (eq. 10), the
learners' inflation updating rule (eq. 12), the AR(1) cost-push shock and a
target criterion. This module evaluates

    loss = Var(pi) + alpha Var(x),  alpha = kappa / 7.87,  beta = 1,

for the criteria in their Table 2. Its Tables D1 (baseline) and D2 (average
over a belief grid) are the published-benchmark gate for this project.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TypedDict

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import ordqz, solve_discrete_lyapunov
from scipy.optimize import minimize, minimize_scalar

Array = NDArray[np.float64]
INDETERMINATE = 1e9


@dataclass(frozen=True)
class Economy:
    """Calibration of BGR Section 5 / Appendix D (defaults are their baseline)."""

    lam: float = 0.5
    gain: float = 0.08
    rho: float = 0.95
    kappa: float = 0.1
    beta: float = 1.0
    rho_u: float = 0.5
    sd_u: float = 0.1
    elasticity: float = 7.87

    @property
    def alpha(self) -> float:
        return self.kappa / self.elasticity


# Belief grid of BGR Section 5.2 / Appendix D.2.
ROBUST_GRID = tuple(
    Economy(lam=lam, gain=g, rho=r)
    for lam in (0.0, 0.25, 0.5, 0.75, 1.0)
    for g in (0.0, 0.01, 0.08, 0.25, 1.0)
    for r in (0.95, 0.99)
)


def loss(e: Economy, lags: Iterable[float] = (), psi: float = 0.0,
         gamma: float = 0.0) -> float:
    """Loss under ``x_t = -psi/(1-gamma L) pi_t - sum_j lags[j-1] pi_{t-j}``.

    ``psi, gamma`` give IT (gamma=0), WAIT (0<gamma<1) or approximately PLT
    (gamma -> 1). ``lags`` gives the finite weights on pi_{t-1}, pi_{t-2}, ...
    For a k-year average use ``psi = Psi/(4k)`` and ``lags = [Psi/(4k)]*(4k-1)``.
    Returns ``INDETERMINATE`` without a unique stable solution.
    """
    lag_w = list(lags)
    K = len(lag_w)
    geo = gamma > 0
    ns = 2 + K + int(geo)
    ip, ix = ns, ns + 1
    N = np.zeros((ns + 2, ns + 2))
    M = np.zeros_like(N)
    M[:ns, :ns] = np.eye(ns)
    N[0, 0] = e.rho_u
    N[1, 1] = e.rho * (1 - e.gain)
    N[1, ip] = e.rho * e.gain
    if K:
        N[2, ip] = 1
        for j in range(1, K):
            N[2 + j, 1 + j] = 1
    if geo:
        N[ns - 1, ns - 1] = gamma
        N[ns - 1, ip] = 1
    N[ip, ip] = 1
    N[ip, ix] = -e.kappa
    N[ip, 0] = -1
    N[ip, 1] = -(1 - e.lam) * e.beta * e.rho
    M[ip, ip] = e.lam * e.beta
    N[ix, ix] = 1
    N[ix, ip] = psi
    for j, w in enumerate(lag_w, start=1):
        N[ix, 1 + j] = w
    if geo:
        N[ix, ns - 1] = psi * gamma
    _, _, aa, bb, _, Z = ordqz(N, M, sort="iuc", output="complex")
    roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
    if int(np.sum(abs(roots) < 1 - 1e-9)) != ns:
        return INDETERMINATE
    F = np.linalg.solve(Z[:ns, :ns].T, Z[ns:, :ns].T).T
    if np.max(abs(F.imag)) > 1e-8:
        return INDETERMINATE
    F = F.real
    T = N[:ns, :ns] + N[:ns, ns:] @ F
    B = np.zeros((ns, 1))
    B[0, 0] = e.sd_u
    V = F @ solve_discrete_lyapunov(T, B @ B.T) @ F.T
    return float(V[0, 0] + e.alpha * V[1, 1])


def average_loss(grid: Iterable[Economy], lags: Iterable[float] = (), psi: float = 0.0,
                 gamma: float = 0.0) -> float:
    """Mean loss over a belief grid; indeterminacy anywhere is disqualifying."""
    lag_w = list(lags)
    values = [loss(e, lag_w, psi, gamma) for e in grid]
    return INDETERMINATE if max(values) >= INDETERMINATE else float(np.mean(values))


class AverageRule(TypedDict):
    psi: float
    lags: list[float]


def aitk(psi_avg: float, years: int) -> AverageRule:
    """Rule arguments for a k-year arithmetic average with coefficient on the mean."""
    n = 4 * years
    return {"psi": psi_avg / n, "lags": [psi_avg / n] * (n - 1)}


def optimize(grid: tuple[Economy, ...], family: str, years: int = 1) -> dict[str, float]:
    """Minimize (average) loss over one rule family.

    Families: ``IT``, ``WAIT``, ``PLT`` (gamma = .99999) and ``AIT`` (k-year
    arithmetic average, searched on a grid then refined, because the loss is
    not unimodal in the coefficient).
    """
    if family == "IT":
        r = minimize_scalar(lambda v: average_loss(grid, psi=v), bounds=(0.1, 60),
                            method="bounded", options={"xatol": 1e-8})
        return {"psi": float(r.x), "loss": float(r.fun)}
    if family == "PLT":
        r = minimize_scalar(lambda v: average_loss(grid, psi=v, gamma=0.99999),
                            bounds=(0.1, 60), method="bounded", options={"xatol": 1e-8})
        return {"psi": float(r.x), "gamma": 1.0, "loss": float(r.fun)}
    if family == "WAIT":
        best: dict[str, float] | None = None
        for g0 in (0.3, 0.6, 0.85):
            r = minimize(lambda v: average_loss(grid, psi=v[0], gamma=v[1])
                         if 0 < v[1] < 1 and v[0] > 0 else INDETERMINATE,
                         [10.0, g0], method="Nelder-Mead",
                         options={"xatol": 1e-7, "fatol": 1e-14, "maxiter": 4000})
            if best is None or r.fun < best["loss"]:
                best = {"psi": float(r.x[0]), "gamma": float(r.x[1]), "loss": float(r.fun)}
        assert best is not None
        return best
    if family == "AIT":
        coarse = np.linspace(0.5, 120, 240)
        vals = [average_loss(grid, **aitk(v, years)) for v in coarse]
        j = int(np.argmin(vals))
        lo, hi = coarse[max(j - 1, 0)], coarse[min(j + 1, len(coarse) - 1)]
        r = minimize_scalar(lambda v: average_loss(grid, **aitk(v, years)),
                            bounds=(lo, hi), method="bounded")
        return {"psi": float(r.x), "loss": float(r.fun), "at_bound": float(j == len(coarse) - 1)}
    raise ValueError(f"Unknown family {family}")
