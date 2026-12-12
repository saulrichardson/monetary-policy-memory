"""Stage A numerical checks for the Brassil--Gibbs--Ryan (2025) bridge.

Run from the project directory:
    uv run python docs/communication/bgr_stage_a_checks.py

Check 1 reproduces rows of RDP 2025-02 Table D1 (unconstrained case) from the
paper's equations (10) and (12) and the simple target criteria in its
Table 2. Check 2 verifies that the one-period (quasi-differenced) hybrid IS
curve derived in BGR_DERIVATION.md solves the paper's infinite-horizon IS
curve (11), extended with learned policy-rate expectations, inside the
Eo--Lie economy under an Eo--Lie interest-rate rule. Check 3 confirms that
full rationality (lambda = lambda_i = 1) recovers the baseline solver.

These are verification scripts, not the extension's implementation.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.linalg import ordqz, solve_discrete_lyapunov
from scipy.optimize import minimize, minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from eolie.memory_design import design_matrices  # noqa: E402
from eolie.model import Params, coefficients  # noqa: E402


def qz_solve(N: np.ndarray, M: np.ndarray, ns: int) -> tuple[np.ndarray, np.ndarray] | None:
    """Return (F, T) for N w_t = M E_t w_{t+1}, or None if not determinate."""
    _, _, aa, bb, _, Z = ordqz(N, M, sort="iuc", output="complex")
    roots = np.divide(aa, bb, out=np.full_like(aa, np.inf), where=abs(bb) > 1e-12)
    if int(np.sum(abs(roots) < 1 - 1e-9)) != ns:
        return None
    F = np.linalg.solve(Z[:ns, :ns].T, Z[ns:, :ns].T).T
    if np.max(abs(F.imag)) > 1e-8:
        return None
    F = F.real
    return F, N[:ns, :ns] + N[:ns, ns:] @ F


# ---------------------------------------------------------------- Check 1
LAM, GAIN, RHO, KAP, RHO_U = 0.5, 0.08, 0.95, 0.1, 0.5
ALPHA = KAP / 7.87


def d1_loss(weights: list[float], gamma: float = 0.0, beta: float = 1.0) -> float:
    """Var(pi) + alpha Var(x) under x_t = -sum_j w_j pi_{t-j} (+ geometric tail).

    With gamma > 0 and a single weight Psi, the criterion is
    x_t = -Psi / (1 - gamma L) pi_t (WAIT; gamma -> 1 approximates PLT).
    """
    K = len(weights) - 1
    geo = gamma > 0
    ns = 2 + K + int(geo)
    n = ns + 2
    ip, ix = ns, ns + 1
    N = np.zeros((n, n))
    M = np.zeros((n, n))
    M[:ns, :ns] = np.eye(ns)
    N[0, 0] = RHO_U
    N[1, 1] = RHO * (1 - GAIN)
    N[1, ip] = RHO * GAIN
    if K:
        N[2, ip] = 1
        for j in range(1, K):
            N[2 + j, 1 + j] = 1
    if geo:
        N[ns - 1, ns - 1] = gamma
        N[ns - 1, ip] = 1
    N[ip, ip] = 1
    N[ip, ix] = -KAP
    N[ip, 0] = -1
    N[ip, 1] = -(1 - LAM) * beta * RHO
    M[ip, ip] = LAM * beta
    N[ix, ix] = 1
    N[ix, ip] = weights[0]
    for j in range(1, K + 1):
        N[ix, 1 + j] = weights[j]
    if geo:
        N[ix, ns - 1] = weights[0] * gamma
    out = qz_solve(N, M, ns)
    if out is None:
        return 1e9
    F, T = out
    B = np.zeros((ns, 1))
    B[0, 0] = 0.1
    V = F @ solve_discrete_lyapunov(T, B @ B.T) @ F.T
    return float(V[0, 0] + ALPHA * V[1, 1])


def check_table_d1() -> None:
    print("Check 1: RDP 2025-02 Table D1, unconstrained case (beta = 1)")
    it = minimize_scalar(lambda p: d1_loss([p]), bounds=(1, 40), method="bounded")
    base = it.fun
    wait = minimize(lambda v: d1_loss([v[0]], v[1]), [8, 0.5], method="Nelder-Mead",
                    options=dict(xatol=1e-7, fatol=1e-14, maxiter=4000))
    plt = minimize_scalar(lambda p: d1_loss([p], 0.99999), bounds=(1, 40), method="bounded")
    rows = [
        ("IT", f"Psi={it.x:.2f}", 0.0, "0 / Psi 11.6"),
        ("WAIT", f"Psi={wait.x[0]:.2f}, gamma={wait.x[1]:.3f}", 100 * (wait.fun / base - 1),
         "-6.6 / Psi 8.4, gamma .52"),
        ("PLT (gamma=.99999)", f"Psi={plt.x:.2f}", 100 * (plt.fun / base - 1), "6.6 / Psi 9.1"),
    ]
    for k, printed_psi, printed in [(1, 21.5, "7.7"), (2, 13.0, "48.8"), (5, 31.3, "96.5")]:
        n = 4 * k
        rows.append((f"{k}-yr AIT at printed Psi", f"Psi(avg)={printed_psi}",
                     100 * (d1_loss([printed_psi / n] * n) / base - 1), printed))
        grid = np.linspace(0.5, 80, 1600)
        vals = [d1_loss([p / n] * n) for p in grid]
        j = int(np.argmin(vals))
        rows.append((f"{k}-yr AIT, wider search", f"Psi(avg)={grid[j]:.1f}",
                     100 * (vals[j] / base - 1), "(not printed)"))
    for name, coef, rel, printed in rows:
        print(f"  {name:28s} {coef:28s} loss vs IT {rel:7.2f}%   printed: {printed}")


# ---------------------------------------------------------------- Check 2/3
def hybrid_system(lam: float, lam_i: float, gain: float, rho_b: float,
                  kind: str, rho: float, k_pi: float, k_x: float,
                  p: Params = Params(), **kw: float) -> tuple[np.ndarray, np.ndarray, int]:
    """Eo--Lie economy with BGR beliefs, using the quasi-differenced hybrid IS.

    State vector appends learner states omega^pi_{t-1}, omega^x_{t-1},
    omega^i_{t-1} to the baseline states. Jumps: x, pi, i (baseline order).
    """
    N0, M0, names = design_matrices(kind, rho, k_pi, k_x, p, **kw)
    ns0 = len(names)
    ns = ns0 + 3
    n = ns + 3
    N = np.zeros((n, n))
    M = np.zeros((n, n))
    # Copy baseline state rows/cols and rule row into enlarged system.
    idx = list(range(ns0)) + list(range(ns, ns + 3))
    for r_new, r_old in zip(idx, range(ns0 + 3)):
        N[r_new, idx] = N0[r_old]
        M[r_new, idx] = M0[r_old]
    wp, wx, wi = ns0, ns0 + 1, ns0 + 2
    ix, ip, ii = ns, ns + 1, ns + 2
    for k in (wp, wx, wi):
        M[k, :] = 0
        M[k, k] = 1
        N[k, :] = 0
        N[k, k] = rho_b * (1 - gain)
    N[wp, ip] = rho_b * gain
    N[wx, ix] = rho_b * gain
    N[wi, ii] = rho_b * gain
    c = coefficients(p)
    a, beta = c["a"], p.beta
    cb = rho_b / (1 - beta * rho_b)
    # Hybrid IS, multiplied by a. Terms in omega_t are substituted using the
    # updating rule so that the row is written in w_t.
    N[ix, :] = 0
    M[ix, :] = 0
    N[ix, ix] = a
    M[ix, ix] = a * (beta + (1 - beta) * lam)
    M[ix, ip] = lam
    M[ix, ii] = (1 - lam_i) * beta
    N[ix, ii] += 1
    N[ix, 0] = -c["natural_rate_z"]
    N[ix, 1] = -c["natural_rate_g"]

    def omega_diff(row: int, w_state: int, z_jump: int, coef: float) -> None:
        # coef * (omega_{t-1} - beta * omega_t) moved to N with sign -coef.
        N[row, w_state] -= coef * (1 - beta * rho_b * (1 - gain))
        N[row, z_jump] -= coef * (-beta * rho_b * gain)

    omega_diff(ix, wx, ix, a * (1 - lam) * (1 - beta) * cb)
    omega_diff(ix, wp, ip, (1 - lam) * cb)
    omega_diff(ix, wi, ii, -(1 - lam_i) * beta * cb)
    # Hybrid Phillips curve (BGR eq. 10) with Eo--Lie slope and markup loading.
    N[ip, :] = 0
    M[ip, :] = 0
    N[ip, ip] = 1
    N[ip, ix] = -c["kappa"]
    N[ip, 2] = -c["markup_loading"]
    N[ip, wp] = -(1 - lam) * beta * rho_b
    M[ip, ip] = lam * beta
    return N, M, ns


def check_hybrid_is() -> None:
    p = Params()
    c = coefficients(p)
    a, beta = c["a"], p.beta
    print("\nCheck 2: quasi-differenced hybrid IS solves the infinite-horizon IS")
    for (lam, lam_i, gain, rho_b) in [(0.5, 1.0, 0.08, 0.95), (0.5, 0.7, 0.08, 0.95),
                                      (0.3, 0.5, 0.05, 0.9)]:
        N, M, ns = hybrid_system(lam, lam_i, gain, rho_b, "current", 0.8, 1.5, 0.5)
        out = qz_solve(N, M, ns)
        if out is None:
            print(f"  lam={lam} lam_i={lam_i}: no unique stable solution")
            continue
        F, T = out
        Fx, Fp, Fi = F[0], F[1], F[2]
        inv = np.linalg.inv(np.eye(ns) - beta * T)
        ns0 = ns - 3
        wp, wx, wi = ns0, ns0 + 1, ns0 + 2
        cb = rho_b / (1 - beta * rho_b)
        rng = np.random.default_rng(0)
        worst = 0.0
        for _ in range(20):
            s = rng.normal(size=ns)
            sum_x1 = Fx @ T @ inv @ s            # sum_{T>=t} beta^{T-t} E_t x_{T+1}
            sum_p1 = Fp @ T @ inv @ s
            sum_i1 = beta * Fi @ T @ inv @ s      # sum_{T>=t+1} beta^{T-t} E_t i_T
            rn = np.zeros(ns)
            rn[0], rn[1] = c["natural_rate_z"], c["natural_rate_g"]
            sum_rn = rn @ inv @ s
            hat_x = lam * sum_x1 + (1 - lam) * cb * s[wx]
            hat_p = lam * sum_p1 + (1 - lam) * cb * s[wp]
            hat_i = Fi @ s + lam_i * sum_i1 + (1 - lam_i) * beta * cb * s[wi]
            rhs = (1 - beta) * hat_x - (hat_i - hat_p - sum_rn) / a
            worst = max(worst, abs(Fx @ s - rhs))
        print(f"  lam={lam} lam_i={lam_i} g={gain} rho={rho_b}: max |residual of eq. (11)| = {worst:.2e}")

    print("\nCheck 3: lam = lam_i = 1 recovers the baseline Eo--Lie solution")
    from eolie.memory_design import solve_design
    for kind, rho, kpi, kx, kw in [("current", 0.8, 1.5, 0.5, {}),
                                   ("rolling", 0.8, 1.5, 0.5, {"window": 12}),
                                   ("accumulator", 1.0, 0.188, 0.166, {"decay": 0.991})]:
        base = solve_design(kind, rho, kpi, kx, p, **kw)
        N, M, ns = hybrid_system(1.0, 1.0, 0.08, 0.95, kind, rho, kpi, kx, p, **kw)
        out = qz_solve(N, M, ns)
        assert out is not None
        F, _ = out
        ns0 = ns - 3
        diff = np.max(abs(F[:, :ns0] - base.F)) if hasattr(base, "F") else float("nan")
        print(f"  {kind:12s}: max |F_hybrid - F_baseline| = {diff:.2e}; "
              f"learner-state loadings {np.max(abs(F[:, ns0:])):.2e}")


if __name__ == "__main__":
    check_table_d1()
    check_hybrid_is()
