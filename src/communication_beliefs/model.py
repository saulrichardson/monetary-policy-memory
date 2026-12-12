"""Eo--Lie economy with boundedly rational, partly learned expectations.

Beliefs follow Brassil, Gibbs and Ryan (2025, RBA RDP 2025-02). A weight
``lam`` of inflation and output-gap expectations is model consistent and the
rest comes from constant-gain learners. This module adds learned policy-rate
expectations with model-consistent weight ``lam_i`` (their Appendix B.1).
The demand block is BGR's infinite-horizon IS curve written in the
quasi-differenced form derived in ``docs/communication/BGR_DERIVATION.md``:

    x_t = [beta + (1-beta) lam] E_t x_{t+1} + (1-lam)(1-beta) c dw^x_t
          - a^{-1}[ i_t - (1-lam_i) beta E_t i_{t+1} + (1-lam_i) beta c dw^i_t
                    - lam E_t pi_{t+1} - (1-lam) c dw^pi_t - r^n_t ],

where ``c = rho_b / (1 - beta rho_b)`` and ``dw^z_t = w^z_{t-1} - beta w^z_t``.
The Phillips curve is BGR eq. (10) with the Eo--Lie slope and markup loading.
Policy rules are the baseline Eo--Lie memory rules from
:func:`eolie.memory_design.design_matrices`. At ``lam = lam_i = 1`` the
system is exactly the baseline economy.

Units and timing follow :mod:`eolie.model`: quarterly decimal log deviations.
Learner states ``w^z_{t-1}`` are predetermined at ``t``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import ordqz, solve_discrete_lyapunov

from eolie.memory_design import design_matrices
from eolie.model import Params, Policy, Solution, coefficients

Array = NDArray[np.float64]

LEARNER_STATES = ("learner_inflation", "learner_output_gap", "learner_rate")


@dataclass(frozen=True)
class Beliefs:
    """Expectation-formation parameters.

    Parameters
    ----------
    lam : float
        Weight on model-consistent inflation and output-gap forecasts. This
        stands for understanding policy's general-equilibrium implications.
    lam_i : float
        Weight on the model-consistent (announced) policy-rate path in
        expectations of future rates. This stands for receiving and believing
        the path.
    gain : float
        Steady-state Kalman gain of the learners.
    rho_b : float
        Persistence learners attribute to the unobserved component.

    Notes
    -----
    These are belief-mixture parameters of a representative decision maker
    (BGR footnote 5). They are not measured population shares.
    """

    lam: float = 1.0
    lam_i: float = 1.0
    gain: float = 0.08
    rho_b: float = 0.95

    def __post_init__(self) -> None:
        for name in ("lam", "lam_i", "gain"):
            v = getattr(self, name)
            if not 0 <= v <= 1:
                raise ValueError(f"{name} must lie in [0, 1]")
        if not 0 <= self.rho_b < 1:
            raise ValueError("rho_b must lie in [0, 1)")


@dataclass(frozen=True)
class Rule:
    """Eo--Lie memory rule in impact-gain form (see ``design_matrices``)."""

    kind: str = "current"
    rho: float = 0.8
    k_pi: float = 0.3
    k_x: float = 0.1
    window: int = 12
    decay: float = 11 / 13


def matrices(beliefs: Beliefs, rule: Rule, p: Params = Params()) -> tuple[Array, Array, tuple[str, ...]]:
    """Build ``N w_t = M E_t w_{t+1}`` with learner states appended.

    Returns
    -------
    N, M : ndarray
        System matrices. ``w`` stacks the baseline states, the three learner
        states ``w^pi_{t-1}, w^x_{t-1}, w^i_{t-1}``, then output gap,
        inflation and policy rate.
    names : tuple of str
        State names; baseline ordering is preserved (``lag_rate`` stays at
        index 3).
    """
    N0, M0, names0 = design_matrices(
        rule.kind, rule.rho, rule.k_pi, rule.k_x, p, rule.window, rule.decay
    )
    ns0 = len(names0)
    ns = ns0 + 3
    n = ns + 3
    N = np.zeros((n, n))
    M = np.zeros((n, n))
    idx = list(range(ns0)) + list(range(ns, ns + 3))
    for r_new, r_old in zip(idx, range(ns0 + 3), strict=True):
        N[r_new, idx] = N0[r_old]
        M[r_new, idx] = M0[r_old]
    wp, wx, wi = ns0, ns0 + 1, ns0 + 2
    ix, ip, ii = ns, ns + 1, ns + 2
    b = beliefs
    for k, jump in ((wp, ip), (wx, ix), (wi, ii)):
        M[k, k] = 1
        N[k, k] = b.rho_b * (1 - b.gain)
        N[k, jump] = b.rho_b * b.gain
    c = coefficients(p)
    a, beta = c["a"], p.beta
    cb = b.rho_b / (1 - beta * b.rho_b)
    N[ix, :] = 0
    M[ix, :] = 0
    N[ix, ix] = a
    N[ix, ii] = 1
    N[ix, 0] = -c["natural_rate_z"]
    N[ix, 1] = -c["natural_rate_g"]
    M[ix, ix] = a * (beta + (1 - beta) * b.lam)
    M[ix, ip] = b.lam
    M[ix, ii] = (1 - b.lam_i) * beta

    def add_learning_difference(state: int, jump: int, coef: float) -> None:
        # Moves coef * (w_{t-1} - beta w_t) to the left-hand side, using
        # w_t = rho_b (1-gain) w_{t-1} + rho_b gain z_t.
        N[ix, state] -= coef * (1 - beta * b.rho_b * (1 - b.gain))
        N[ix, jump] += coef * beta * b.rho_b * b.gain

    add_learning_difference(wx, ix, a * (1 - b.lam) * (1 - beta) * cb)
    add_learning_difference(wp, ip, (1 - b.lam) * cb)
    add_learning_difference(wi, ii, -(1 - b.lam_i) * beta * cb)
    N[ip, :] = 0
    M[ip, :] = 0
    N[ip, ip] = 1
    N[ip, ix] = -c["kappa"]
    N[ip, 2] = -c["markup_loading"]
    N[ip, wp] = -(1 - b.lam) * beta * b.rho_b
    M[ip, ip] = b.lam * beta
    return N, M, (*names0, *LEARNER_STATES)


def solve(beliefs: Beliefs, rule: Rule, p: Params = Params()) -> Solution:
    """Solve for the unique stable equilibrium.

    Returns
    -------
    eolie.model.Solution
        Same layout as the baseline, so :func:`eolie.model.moments` applies.

    Raises
    ------
    ValueError
        If the equilibrium is not unique and stable, is ill-conditioned, or
        is materially complex.
    """
    N, M, names = matrices(beliefs, rule, p)
    ns = len(names)
    _, _, aa, bb, _, Z = ordqz(N, M, sort="iuc", output="complex")
    roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
    stable = int(np.sum(abs(roots) < 1 - 1e-9))
    if stable != ns:
        raise ValueError(f"{stable} stable roots; expected {ns}")
    condition = float(np.linalg.cond(Z[:ns, :ns]))
    if condition > 1e10:
        raise ValueError("Ill-conditioned stable graph")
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
    policy = Policy(
        rho=float(rule.rho) if rule.rho < 1 else 0.0,
        phi_pi=float("nan"),
        phi_x=float("nan"),
        kind="geometric" if rule.kind == "accumulator" else rule.kind,
        window=int(rule.window) if rule.kind == "rolling" else 1,
        decay=float(rule.decay) if rule.kind in ("geometric", "accumulator") and rule.decay < 1 else 0,
    )
    return Solution(
        p, policy, T, B, F[[1, 0, 2]], cov, F, residual,
        float(max(abs(np.linalg.eigvals(T)))), stable, condition, names,
    )


def is_residual(beliefs: Beliefs, rule: Rule, p: Params = Params(), draws: int = 20,
                seed: int = 0, *, rng: np.random.Generator | None = None) -> float:
    """Max residual of BGR's infinite-horizon IS curve (11) at random states.

    The infinite sums are evaluated directly from the solved transition,
    ``sum_k beta^k E_t s_{t+k} = (I - beta T)^{-1} s_t``. This is an independent
    check of the quasi-differenced demand row.
    """
    s = solve(beliefs, rule, p)
    c = coefficients(p)
    a, beta = c["a"], p.beta
    b = beliefs
    ns = len(s.state_names)
    wp, wx, wi = ns - 3, ns - 2, ns - 1
    Fx, Fp, Fi = s.F[0], s.F[1], s.F[2]
    inv = np.linalg.inv(np.eye(ns) - beta * s.T)
    cb = b.rho_b / (1 - beta * b.rho_b)
    rn = np.zeros(ns)
    rn[0], rn[1] = c["natural_rate_z"], c["natural_rate_g"]
    if rng is None:
        rng = np.random.default_rng(seed)
    worst = 0.0
    for _ in range(draws):
        st = rng.normal(size=ns)
        hat_x = b.lam * Fx @ s.T @ inv @ st + (1 - b.lam) * cb * st[wx]
        hat_p = b.lam * Fp @ s.T @ inv @ st + (1 - b.lam) * cb * st[wp]
        hat_i = (Fi @ st + b.lam_i * beta * Fi @ s.T @ inv @ st
                 + (1 - b.lam_i) * beta * cb * st[wi])
        rhs = (1 - beta) * hat_x - (hat_i - hat_p - rn @ inv @ st) / a
        worst = max(worst, abs(float(Fx @ st - rhs)))
    return worst
