"""First-order Eo and Lie (2020) model and explicit policy-memory kernels.

All internal variables are quarterly decimal log deviations. Exogenous shocks
are productivity, government spending, and the net markup, in that order.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import ordqz, solve_discrete_lyapunov

Array = NDArray[np.float64]


@dataclass(frozen=True)
class Params:
    """Structural parameters from the printed Eo--Lie calibration.

    Parameters
    ----------
    sigma : float
        Curvature of utility in the consumption--leisure composite.
    gamma : float
        Leisure exponent in that composite.
    beta : float
        Quarterly household discount factor.
    markup : float
        Steady-state net markup; the gross markup is ``1 + markup``.
    gov_share : float
        Steady-state government spending as a share of output.
    calvo : float
        Quarterly probability that a firm cannot reset its price.
    rho_z, rho_g, rho_m : float
        AR(1) persistence of productivity, government spending, and markup.
    sd_z, sd_g, sd_m : float
        Standard deviations of their independent innovations, in decimal
        log units. Government spending is a level, not a spending share.

    Notes
    -----
    Defaults reproduce the published calibration without fitting the printed
    benchmark moments. The model is a first-order approximation around its
    zero-inflation steady state.
    """

    sigma: float = 2.0
    gamma: float = 3.86
    beta: float = 1.04 ** (-0.25)
    markup: float = 0.25
    gov_share: float = 0.17
    calvo: float = 0.8
    rho_z: float = 0.95
    rho_g: float = 0.56
    rho_m: float = 0.64
    sd_z: float = 0.007
    sd_g: float = 0.224
    sd_m: float = 0.115


@dataclass(frozen=True)
class Policy:
    """Interest-rate rule with normalized weights on inflation observations.

    Parameters
    ----------
    rho : float
        Weight on last quarter's interest rate, in ``[0, 1)``.
    phi_pi : float
        Response to the inflation signal before interest-rate smoothing.
    phi_x : float
        Response to the current output gap before interest-rate smoothing.
        This is the printed quarterly coefficient, without annualization.
    kind : {'current', 'rolling', 'geometric'}
        Inflation signal used by the rule. The output gap is always current.
    window : int
        Number of equally weighted observations for a rolling average,
        including current inflation. Ignored for other signal types.
    decay : float
        Weight on the previous average for geometric memory, in ``[0, 1)``.
        The current observation receives weight ``1 - decay``. Ignored by
        current-inflation and rolling-average rules.
    """

    rho: float = 0.8
    phi_pi: float = 1.5
    phi_x: float = 0.5
    kind: str = "current"
    window: int = 1
    decay: float = 0.0


@dataclass
class Solution:
    """Stable rational-expectations solution and stationary state covariance.

    Attributes
    ----------
    params : Params
        Structural calibration used to solve the model.
    policy : Policy
        Interest-rate rule used to solve the model.
    T : ndarray of shape (n_state, n_state)
        Transition matrix in ``s[t+1] = T @ s[t] + B @ epsilon[t+1]``.
    B : ndarray of shape (n_state, 3)
        Loadings on independent, unit-variance innovations to productivity,
        spending, and markup, in that order.
    H : ndarray of shape (3, n_state)
        Observation matrix for current inflation, output gap, and nominal
        interest rate, in decimal quarterly log deviations.
    cov : ndarray of shape (n_state, n_state)
        Unconditional state covariance from the discrete Lyapunov equation.
    F : ndarray of shape (3, n_state)
        Equilibrium graph for jump variables ordered as output gap,
        inflation, and interest rate. Its order differs from ``H``.
    residual : float
        Maximum absolute residual of the equilibrium matrix identity.
    spectral_radius : float
        Largest absolute eigenvalue of ``T``; stability requires less than 1.
    stable_roots : int
        Number of stable generalized eigenvalues in the QZ decomposition.
    condition : float
        Condition number of the state block of the stable invariant space.
    state_names : tuple of str
        State ordering: current exogenous shocks, lagged interest rate, and
        any inflation-history states required by the selected policy.

    Notes
    -----
    Multiplying inflation and interest-rate observations by 400 gives
    annualized percentage-point deviations. Multiplying the output gap by
    100 gives percent deviations from flexible-price output.
    """

    params: Params
    policy: Policy
    T: Array
    B: Array
    H: Array
    cov: Array
    F: Array
    residual: float
    spectral_radius: float
    stable_roots: int
    condition: float
    state_names: tuple[str, ...]


def coefficients(p: Params) -> dict[str, float]:
    """Derive the linear equilibrium coefficients from structural parameters.

    Parameters
    ----------
    p : Params
        Structural calibration; the printed source calibration is provided
        by ``Params()``.

    Returns
    -------
    dict of str to float
        Steady-state labor, labor/leisure ratio, marginal-cost sensitivity,
        natural-output shock loadings, IS coefficient ``a``, natural-rate
        shock loadings, Calvo factor, Phillips slope ``kappa``, and markup
        shock loading. Names correspond to the derivation in the project
        mathematical appendix.

    Notes
    -----
    The markup loading includes markup persistence because the source's
    time-varying desired markup is outside its recursive pricing auxiliary.
    Changing ``calvo`` changes both this loading and the Phillips slope.
    """
    n = 1 / (1 + p.gamma * (1 - p.gov_share) * (1 + p.markup))
    eta = n / (1 - n)
    mc_y = 1 / (1 - p.gov_share) + eta
    yz = (1 + eta) / mc_y
    yg = p.gov_share / (1 - p.gov_share) / mc_y
    a = p.sigma / (1 - p.gov_share) - p.gamma * (p.sigma - 1) * eta
    vz = -p.gamma * (p.sigma - 1) * eta - a * yz
    vg = p.sigma * p.gov_share / (1 - p.gov_share) - a * yg
    calvo = (1 - p.calvo) * (1 - p.beta * p.calvo) / p.calvo
    return {
        "labor": n,
        "eta": eta,
        "mc_y": mc_y,
        "natural_z": yz,
        "natural_g": yg,
        "a": a,
        "natural_rate_z": vz * (1 - p.rho_z),
        "natural_rate_g": vg * (1 - p.rho_g),
        "calvo_factor": calvo,
        "kappa": calvo * mc_y,
        "markup_loading": (1 - p.calvo)
        * (1 - p.calvo * p.beta * p.rho_m)
        / p.calvo
        * p.markup
        / (1 + p.markup),
    }


def matrices(p: Params, policy: Policy) -> tuple[Array, Array, tuple[str, ...]]:
    """Build the expectational system with predetermined states before jumps.

    Parameters
    ----------
    p : Params
        Structural calibration.
    policy : Policy
        Inflation signal and feedback coefficients defining the rate rule.

    Returns
    -------
    N, M : ndarray
        Square matrices satisfying ``N @ w[t] = M @ E_t[w[t+1]]``.
        The vector ``w`` stacks states, output gap, inflation, and rate.
    state_names : tuple of str
        Ordered names of the state entries of ``w``. Rolling memory adds
        ``window - 1`` lagged inflation states; geometric memory adds one
        lagged-average state.

    Raises
    ------
    ValueError
        If the policy kind, smoothing, decay, or window is invalid.
    """
    if policy.kind not in {"current", "rolling", "geometric"}:
        raise ValueError("Unknown memory kind")
    if not 0 <= policy.rho < 1:
        raise ValueError("Rate smoothing must lie in [0,1)")
    if not 0 <= policy.decay < 1:
        raise ValueError("Memory decay must lie in [0,1)")
    if policy.window < 1:
        raise ValueError("Positive window required")
    lag_count = policy.window - 1 if policy.kind == "rolling" else int(policy.kind == "geometric")
    ns = 4 + lag_count
    names = ("productivity", "spending", "markup", "lag_rate")
    names += (
        tuple("lag_inflation_" + str(j + 1) for j in range(lag_count))
        if policy.kind == "rolling"
        else (("lag_average",) if lag_count else ())
    )
    N = np.zeros((ns + 3, ns + 3))
    M = np.zeros_like(N)
    M[:ns, :ns] = np.eye(ns)
    N[0, 0] = p.rho_z
    N[1, 1] = p.rho_g
    N[2, 2] = p.rho_m
    ix, ip, ii = ns, ns + 1, ns + 2
    N[3, ii] = 1
    if policy.kind == "rolling" and lag_count:
        N[4, ip] = 1
        for j in range(1, lag_count):
            N[4 + j, 3 + j] = 1
    if policy.kind == "geometric":
        N[4, ip] = 1 - policy.decay
        N[4, 4] = policy.decay
    c = coefficients(p)
    N[ns, ix] = c["a"]
    N[ns, ii] = 1
    N[ns, 0] = -c["natural_rate_z"]
    N[ns, 1] = -c["natural_rate_g"]
    M[ns, ix] = c["a"]
    M[ns, ip] = 1
    N[ns + 1, ip] = 1
    N[ns + 1, ix] = -c["kappa"]
    N[ns + 1, 2] = -c["markup_loading"]
    M[ns + 1, ip] = p.beta
    N[ns + 2, ii] = 1
    N[ns + 2, 3] = -policy.rho
    N[ns + 2, ix] = -(1 - policy.rho) * policy.phi_x
    gain = (1 - policy.rho) * policy.phi_pi
    if policy.kind == "rolling":
        N[ns + 2, ip] = -gain / policy.window
        N[ns + 2, 4:ns] = -gain / policy.window
    elif policy.kind == "geometric":
        N[ns + 2, ip] = -gain * (1 - policy.decay)
        N[ns + 2, 4] = -gain * policy.decay
    else:
        N[ns + 2, ip] = -gain
    return N, M, names


def solve(p: Params = Params(), policy: Policy = Policy()) -> Solution:
    """Solve the unique stable rational-expectations equilibrium with QZ.

    Parameters
    ----------
    p : Params, optional
        Structural calibration; defaults to the printed source parameters.
    policy : Policy, optional
        Rate rule; defaults to current inflation with source coefficients.

    Returns
    -------
    Solution
        State transition, innovation and observation matrices, stationary
        covariance, and numerical diagnostics. See ``Solution`` for timing
        and units.

    Raises
    ------
    ValueError
        If the policy is invalid, the stable-root count differs from the
        state count, the invariant graph is ill-conditioned, or the computed
        solution is materially complex.
    numpy.linalg.LinAlgError
        If a required linear system cannot be solved.

    Notes
    -----
    Ordered generalized Schur decomposition selects roots inside the unit
    circle. The stable graph then maps states to forward-looking variables;
    its transition determines the discrete Lyapunov covariance.
    """
    N, M, names = matrices(p, policy)
    ns = len(names)
    _, _, aa, bb, _, Z = ordqz(N, M, sort="iuc", output="complex")
    roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
    nstable = int(np.sum(abs(roots) < 1 - 1e-9))
    if nstable != ns:
        raise ValueError(f"{nstable} stable roots; expected {ns}")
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
    H = F[[1, 0, 2], :]
    cov = solve_discrete_lyapunov(T, B @ B.T)
    graph = np.vstack([np.eye(ns), F])
    residual = float(np.max(abs(N @ graph - M @ graph @ T)))
    return Solution(
        p,
        policy,
        T,
        B,
        H,
        cov,
        F,
        residual,
        float(max(abs(np.linalg.eigvals(T)))),
        nstable,
        condition,
        names,
    )


def moments(s: Solution, output_weight: float = 1.0, rate_weight: float = 0.02) -> dict[str, float]:
    """Calculate stationary standard deviations and quadratic stabilization loss.

    Parameters
    ----------
    s : Solution
        Solved equilibrium with a stationary state covariance.
    output_weight : float, optional
        Weight on output-gap variance; the inflation weight is 1.
    rate_weight : float, optional
        Weight on interest-rate level variance, not rate-change variance.

    Returns
    -------
    dict of str to float
        ``inflation_sd`` and ``rate_sd`` in annualized percentage points,
        ``output_gap_sd`` in percent, ``rate_change_sd`` as the quarterly
        change in the annualized rate, and ``loss`` as the weighted sum of
        the first three squared standard deviations.

    Notes
    -----
    This loss is the source's quadratic stabilization criterion, not a
    second-order consumption-equivalent welfare measure.
    """
    scale = np.array([400.0, 100.0, 400.0])
    V = s.H @ s.cov @ s.H.T
    sd = np.sqrt(np.maximum(np.diag(V), 0)) * scale
    dr = s.H[2].copy()
    dr[3] -= 1
    return {
        "inflation_sd": float(sd[0]),
        "output_gap_sd": float(sd[1]),
        "rate_sd": float(sd[2]),
        "rate_change_sd": float(400 * np.sqrt(max(dr @ s.cov @ dr, 0))),
        "loss": float(sd[0] ** 2 + output_weight * sd[1] ** 2 + rate_weight * sd[2] ** 2),
    }


def impulse_responses(s: Solution, horizon: int = 80) -> Array:
    """Propagate one-standard-deviation innovations from a zero initial state.

    Parameters
    ----------
    s : Solution
        Solved state-space model.
    horizon : int, optional
        Positive number of quarterly responses, including the impact period.

    Returns
    -------
    ndarray of shape (horizon, 3, 3)
        Decimal log responses ordered by quarter, outcome (inflation, output
        gap, rate), and innovation (productivity, spending, markup). Index 0
        is the impact response. Innovations occur independently; columns
        represent separate experiments.
    """
    response = s.B.copy()
    result = []
    for _ in range(horizon):
        result.append(s.H @ response)
        response = s.T @ response
    return np.array(result)


def covariance_by_shock(s: Solution) -> Array:
    """Decompose stationary outcome covariance by independent innovation.

    Parameters
    ----------
    s : Solution
        Solved equilibrium with independent productivity, spending, and
        markup innovations.

    Returns
    -------
    ndarray of shape (3, 3, 3)
        One outcome covariance matrix per innovation, ordered as productivity,
        spending, and markup. Both outcome axes use inflation, output gap,
        and rate in decimal log units. Summing over the first axis gives
        ``s.H @ s.cov @ s.H.T`` up to numerical precision.
    """
    return np.array(
        [
            s.H @ solve_discrete_lyapunov(s.T, np.outer(s.B[:, j], s.B[:, j])) @ s.H.T
            for j in range(3)
        ]
    )
