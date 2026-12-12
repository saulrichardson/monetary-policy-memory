"""Conditional forecast operators sharing a historically inferred linear state.

The module contains no sample selection, coefficient fitting, or scoring.
An external evaluation supplies the origin-only posterior state, observation
means, and observed rate. The three operators then share that information:
the source linear continuation, its rate-only clipped version, and a jointly
resolved rate-floor path with zero future innovations. The latter is a
certainty-equivalent projection, not a nonlinear filtered conditional mean.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from eolie.floor import FloorSolution, solve_episode
from eolie.model import Array, Solution, matrices


@dataclass
class ForecastBundle:
    """Paired forecast paths and diagnostics from one historical origin.

    ``linear``, ``floor``, and ``clipped`` have two columns: inflation and
    the nominal rate, both in annualized log percentage points. Row zero
    forecasts the next quarter, and row three forecasts four quarters ahead.
    The observation means are held fixed throughout each path. If the floor
    solve fails verification, ``floor`` is entirely NaN; linear and clipped
    predictions are still retained so the caller can record the failure.
    """

    linear: Array
    floor: Array
    clipped: Array
    initial_state: Array
    observation_mean: Array
    constrained: FloorSolution
    diagnostics: dict[str, float]

    @property
    def status(self) -> str:
        """Return the constrained solver's explicit acceptance/failure status."""
        return self.constrained.status


def solve_from_state(
    solution: Solution,
    initial_state: Array,
    floor: float,
    *,
    horizon: int = 160,
    max_iterations: int = 200,
    tolerance: float = 1e-10,
    tail_horizon: int = 2000,
) -> FloorSolution:
    """Solve a conditional future path from an arbitrary inherited state.

    State coordinates and quarterly decimal units follow ``solution``.
    The first path period uses the supplied state directly: this function
    does not advance it. All subsequent innovations are zero. A historical
    caller therefore supplies the state at origin+1, not the posterior at
    the origin. The floor is expressed in internal nominal-rate deviations.

    The existing stacked equations, active-set iteration, stable-graph tail,
    and acceptance diagnostics are reused without changing their mathematics.
    """
    initial = np.asarray(initial_state, dtype=float)
    ns = len(solution.state_names)
    if initial.shape != (ns,) or not np.all(np.isfinite(initial)):
        raise ValueError("initial_state must match the finite source-model state vector")
    N, M, _ = matrices(solution.params, solution.policy)
    return solve_episode(
        solution.params,
        solution.policy,
        initial[:3],
        horizon=horizon,
        floor=floor,
        max_iterations=max_iterations,
        tolerance=tolerance,
        tail_horizon=tail_horizon,
        linear_solution=solution,
        system_matrices=(N, M),
        initial_state=initial,
    )


def forecast_from_origin(
    solution: Solution,
    posterior_state: Array,
    observation_mean: Array,
    observed_rate: float,
    *,
    observed_floor: float = 0.0,
    horizon: int = 160,
    max_iterations: int = 200,
    tolerance: float = 1e-10,
    tail_horizon: int = 2000,
) -> ForecastBundle:
    """Compare forecast operators using the same origin-only information.

    Parameters
    ----------
    solution
        Source-policy linear equilibrium used for the historical filter.
        The empirical protocol uses the original current-inflation rule,
        not a counterfactual optimized policy.
    posterior_state
        State after processing observations through the forecast origin.
    observation_mean
        Two origin-estimated offsets, ordered inflation then rate, in
        annualized log percentage points. Both stay fixed during the path.
    observed_rate
        Actual rate observation at the origin in annualized log percentage
        points, after the same transformation used by the linear filter.
        This is not the untransformed FRED FEDFUNDS percentage value.
    observed_floor
        Physical nominal-rate floor in those same observed units. It maps
        to ``(observed_floor - observation_mean[1]) / 400`` internally.
    horizon, max_iterations, tolerance, tail_horizon
        Computational horizon and acceptance settings of the shared solver.

    Returns
    -------
    ForecastBundle
        Array row ``h-1`` predicts the observation at origin+h. The original
        linear filter's rate match and the explicit actual-rate insertion
        are recorded as diagnostics. All operators use the inserted state.

    Notes
    -----
    The initial future state is ``T @ posterior_state``; its inherited-rate
    entry is explicitly set to the actual origin rate minus its offset.
    A zero-noise filter with an observed origin rate makes these numerically
    identical. Explicit insertion also documents the conditioning convention.
    The clipped baseline changes only the linear rate; its inflation forecast
    is identical to the linear forecast. The constrained operator resolves
    private expectations, so inflation can change before the floor binds.
    """
    posterior = np.asarray(posterior_state, dtype=float)
    mean = np.asarray(observation_mean, dtype=float)
    ns = len(solution.state_names)
    if posterior.shape != (ns,) or not np.all(np.isfinite(posterior)):
        raise ValueError("posterior_state must match the finite source-model state vector")
    if mean.shape != (2,) or not np.all(np.isfinite(mean)):
        raise ValueError("observation_mean must contain finite inflation and rate offsets")
    if not np.isfinite(observed_rate) or not np.isfinite(observed_floor):
        raise ValueError("Observed rate and floor must be finite")
    if horizon < 2:
        raise ValueError("A computational horizon of at least two quarters is required")
    internal_floor = float((observed_floor - mean[1]) / 400)
    if internal_floor >= 0:
        raise ValueError("Observed floor must lie below the frozen rate mean for a linear tail")
    initial = solution.T @ posterior
    rate_slot = solution.state_names.index("lag_rate")
    observed_deviation = float((observed_rate - mean[1]) / 400)
    predicted_inherited = float(initial[rate_slot])
    initial[rate_slot] = observed_deviation
    linear_internal = np.empty((horizon, 3))
    state = initial.copy()
    for t in range(horizon):
        linear_internal[t] = solution.H @ state
        state = solution.T @ state
    linear = mean + 400 * linear_internal[:, [0, 2]]
    clipped = linear.copy()
    clipped[:, 1] = np.maximum(observed_floor, clipped[:, 1])
    constrained = solve_from_state(
        solution,
        initial,
        internal_floor,
        horizon=horizon,
        max_iterations=max_iterations,
        tolerance=tolerance,
        tail_horizon=tail_horizon,
    )
    floor_path = (
        mean + 400 * constrained.outcomes[:, [0, 2]]
        if constrained.status == "converged"
        else np.full((horizon, 2), np.nan)
    )
    origin_rate_from_state = float(mean[1] + 400 * solution.H[2] @ posterior)
    diagnostics = {
        "observed_floor": float(observed_floor),
        "internal_rate_floor": internal_floor,
        "observed_origin_rate": float(observed_rate),
        "origin_rate_from_linear_state": origin_rate_from_state,
        "origin_rate_match_error_annual_log_pp": float(observed_rate - origin_rate_from_state),
        "inherited_rate_adjustment_annual_log_pp": 400 * (observed_deviation - predicted_inherited),
        "initial_inherited_rate_deviation": float(initial[rate_slot]),
        "first_path_period_horizon": 1.0,
        "first_four_floor_quarters": float(constrained.binding[:4].sum()),
        "all_path_floor_quarters": float(constrained.binding.sum()),
        "clipped_linear_quarters": float((linear[:, 1] < observed_floor).sum()),
    }
    return ForecastBundle(
        linear,
        floor_path,
        clipped,
        initial,
        mean.copy(),
        constrained,
        diagnostics,
    )
