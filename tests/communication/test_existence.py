"""Tests for the mixed-integer (any-spell) floor-equilibrium search."""

import json
from pathlib import Path

import numpy as np

from communication_beliefs.episodes import HybridFloorEngine
from communication_beliefs.existence import SCALE, lcp_data, lcp_search, spells
from communication_beliefs.model import Beliefs, Rule

ROOT = Path(__file__).resolve().parents[2]
POLICIES = {q["kind"]: q for q in
            json.loads((ROOT / "results" / "eolie_mechanism_closure.json").read_text())["selected"]}


def _engine(kind: str, beliefs: Beliefs, inheritance: str) -> HybridFloorEngine:
    q = POLICIES[kind]
    rule = Rule(q["kind"], float(q["rho"]), float(q["k_pi"]), float(q["k_x"]),
                int(q.get("window", 12)), float(q.get("decay", 11 / 13)))
    return HybridFloorEngine(beliefs, rule, 0.95, inheritance)


def test_spells_helper() -> None:
    mask = np.array([0, 1, 1, 0, 0, 1, 0, 1], dtype=bool)
    assert spells(mask) == [(1, 3), (5, 6), (7, 8)]
    assert spells(np.zeros(4, dtype=bool)) == []


def test_solve_mask_reproduces_iteration() -> None:
    eng = _engine("geometric", Beliefs(0.6, 0.7), "shadow")
    it = eng.solve(8.0)
    again = eng.solve_mask(8.0, it.binding)
    assert it.status == again.status == "converged"
    assert np.max(abs(it.outcomes - again.outcomes)) < 1e-14
    shifted = np.roll(it.binding, 1)
    assert eng.solve_mask(8.0, shifted).status == "inconsistent_mask"


def test_linear_representation_matches_stacked_solution() -> None:
    """q + M y reproduces the floor-constrained rate path built by the engine."""
    eng = _engine("geometric", Beliefs(0.6, 0.7), "shadow")
    sol = eng.solve(8.0)
    T = 60
    q, m = lcp_data(eng, 8.0, T)
    y = SCALE * np.where(sol.binding, eng.floor - sol.notional_rate, 0.0)[:T]
    w = q + m @ y
    assert np.max(abs(w - SCALE * (sol.outcomes[:T, 2] - eng.floor))) < 1e-9
    assert np.all(w > -1e-9) and np.all(y >= 0) and abs(w @ y) < 1e-9


def test_milp_recovers_the_iterated_equilibrium() -> None:
    eng = _engine("geometric", Beliefs(1.0, 1.0), "shadow")
    it = eng.solve(8.0)
    res = lcp_search(eng, 8.0, T=60, time_limit=60)
    assert res.alpha == 1.0 and res.existence == "exists"
    assert res.verified[0] and np.array_equal(res.solutions[0], it.binding)
    assert res.uniqueness == "unique"


def test_known_solution_skips_existence_and_proves_uniqueness() -> None:
    eng = _engine("current", Beliefs(1.0, 1.0), "actual")
    it = eng.solve(8.0)
    res = lcp_search(eng, 8.0, T=60, time_limit=60, known=it.binding)
    assert res.existence == "exists" and res.uniqueness == "unique"
    assert len(res.solutions) == 1


def test_milp_certifies_nonexistence_where_iteration_cycles() -> None:
    eng = _engine("current", Beliefs(0.8, 1.0), "actual")
    assert eng.solve(8.0).status == "regime_cycle"
    res = lcp_search(eng, 8.0, T=60, time_limit=30)
    assert res.existence == "none" and res.alpha < 1e-6 and res.solutions == []
