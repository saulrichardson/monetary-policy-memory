"""Independent checks of the nonlinear source's local economic coefficients.

Run from the project with ``PYTHONPATH=src python docs/source_math_checks.py``.
This differentiates levels equations from the source appendix, rather than
copying the state-space equilibrium equations. It writes no research results.
"""

from dataclasses import replace
import json

import numpy as np
from scipy.optimize import least_squares

from eolie.model import Params, Policy, coefficients, impulse_responses, moments, solve


def complex_jacobian(function, size):
    """Differentiate an analytic levels function at its log steady state."""
    columns = []
    for j in range(size):
        value = np.zeros(size, dtype=complex)
        value[j] = 1e-25j
        columns.append(np.imag(function(value)) / 1e-25)
    return np.column_stack(columns)


def verify_source_linearization(p=Params()):
    """Check household, natural-output, and pricing coefficients independently."""
    c = coefficients(p)
    nbar = 1 / (1 + p.gamma * (1 - p.gov_share) * (1 + p.markup))
    ybar, gbar = nbar, p.gov_share * nbar
    cbar = ybar - gbar
    mcbar = 1 / (1 + p.markup)
    mubar = cbar ** (-p.sigma) * (1 - nbar) ** (p.gamma * (1 - p.sigma))

    def levels(v):
        # Independent nonlinear resource, labor supply, and potential output.
        y, g, z = ybar * np.exp(v[0]), gbar * np.exp(v[1]), np.exp(v[2])
        cons, labor = y - g, y / z
        mu = cons ** (-p.sigma) * (1 - labor) ** (p.gamma * (1 - p.sigma))
        mc = p.gamma * cons / (1 - labor) / z
        natural = (mcbar * z + p.gamma * g) / (p.gamma + mcbar)
        return np.array([np.log(mu / mubar), np.log(mc / mcbar), np.log(natural / ybar)])

    actual = complex_jacobian(levels, 3)
    expected = np.array([
        [-c["a"], p.sigma * p.gov_share / (1 - p.gov_share), -p.gamma * (p.sigma - 1) * c["eta"]],
        [c["mc_y"], -p.gov_share / (1 - p.gov_share), -(1 + c["eta"])],
        [0, c["natural_g"], c["natural_z"]],
    ])
    household_error = float(np.max(abs(actual - expected)))

    def prices(v):
        # Variables: reset price, markup, k1, k2, inflation, MU, output, MC,
        # next inflation, next k1, next k2. Source Appendix A.8--A.11.
        reset, mark, k1, k2, pi, mu, y, mc, pin, k1n, k2n = v
        theta = p.markup * np.exp(mark)
        elasticity = 1 + 1 / theta
        ab = p.calvo * p.beta
        return np.array([
            np.exp(reset) - (1 + theta) / (1 + p.markup) * np.exp(k1 - k2),
            np.exp(k1) - (1 - ab) * np.exp(mu + y + mc) - ab * np.exp(elasticity * pin + k1n),
            np.exp(k2) - (1 - ab) * np.exp(mu + y) - ab * np.exp((elasticity - 1) * pin + k2n),
            (1 - p.calvo) * np.exp((1 - elasticity) * reset) + p.calvo * np.exp((elasticity - 1) * pi) - 1,
        ])

    jac = complex_jacobian(prices, 11)
    markup_derivative = -jac[0, 1]
    # Independent elimination of the reset-price/k1/k2 linearized conditions.
    ratio = -jac[3, 4] / jac[3, 0]
    # Difference of the K recursions has coefficient alpha*beta on next inflation.
    ab = -jac[1, 9]
    markup_loading = markup_derivative * (1 - ab * p.rho_m) / ratio
    pricing_error = abs(markup_loading - c["markup_loading"])
    reset_ratio_error = abs(ratio - p.calvo / (1 - p.calvo))
    for name, error in [("household", household_error), ("pricing", pricing_error), ("reset_ratio", reset_ratio_error)]:
        if error >= 1e-11:
            raise AssertionError((name, error))
    return {"household_nonlinear_jacobian_max_error": household_error,
            "pricing_elimination_error": float(pricing_error),
            "reset_price_inflation_ratio_error": float(reset_ratio_error),
            "coefficients": c}


def verify_memory_commutativity():
    """Check the exact exchange symmetry when output feedback is absent."""
    errors = []
    for rho, decay in [(.2, .8), (.8, 11 / 13), (.4, .7)]:
        first = solve(Params(), Policy(rho=rho, kind="geometric", decay=decay, phi_x=0))
        second = solve(Params(), Policy(rho=decay, kind="geometric", decay=rho, phi_x=0))
        error = float(np.max(abs(impulse_responses(first, 160) - impulse_responses(second, 160))))
        if error >= 1e-12:
            raise AssertionError((rho, decay, error))
        errors.append({"rho": rho, "decay": decay, "max_irf_difference": error})
    return errors


def rounding_diagnostic():
    """Audit, without adopting, fits confined to printed shock rounding bins."""
    p = Params()
    policies = [Policy(rho=rho, kind=kind, window=12 if kind == "rolling" else 1)
                for rho in [.8, 0.] for kind in ["current", "rolling"]]
    target = np.array([[3.24, 2.37, 3.15], [3.02, 2.43, 2.37],
                       [3.77, 2.03, 7.11], [3.14, 2.21, 4.72]])

    def values(params):
        rows = []
        for policy in policies:
            row = moments(solve(params, policy))
            rows.append([row[k] for k in ["inflation_sd", "output_gap_sd", "rate_sd"]])
        return np.array(rows)

    keys = ["rho_z", "rho_g", "rho_m", "sd_z", "sd_g", "sd_m"]
    midpoint = np.array([getattr(p, k) for k in keys])
    halfwidth = np.array([.005, .005, .005, .0005, .0005, .0005])

    def decode(v):
        return replace(p, **dict(zip(keys, midpoint + v * halfwidth)))

    fit = least_squares(lambda v: (values(decode(v)) - target).ravel(), np.zeros(6),
                        bounds=(-np.ones(6), np.ones(6)), xtol=1e-12, ftol=1e-12,
                        gtol=1e-12, max_nfev=100)
    raw = values(p)
    return {
        "raw_standard_deviations": raw.tolist(),
        "raw_max_difference_pp": float(abs(raw - target).max()),
        "raw_max_relative_difference_percent": float(np.max(abs(raw / target - 1)) * 100),
        "bounded_rounding_max_difference_pp": float(abs(fit.fun).max()),
        "rounding_fit_parameters": dict(zip(keys, map(float, midpoint + fit.x * halfwidth))),
        "interpretation": "A diagnostic only: bounded rounding does not reproduce printed SDs to their precision. The main model retains printed source parameters. This is not independent validation.",
    }


if __name__ == "__main__":
    print(json.dumps({"nonlinear_checks": verify_source_linearization(),
                      "memory_exchange_identity": verify_memory_commutativity(),
                      "source_rounding_diagnostic": rounding_diagnostic()}, indent=2))
