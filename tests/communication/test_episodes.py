"""Tests for floor episodes under hybrid beliefs."""

import json
from pathlib import Path

import numpy as np
import pytest

from communication_beliefs.episodes import HybridFloorEngine
from communication_beliefs.model import Beliefs, Rule
from eolie.shadow_floor import FloorEngine, metrics

ROOT = Path(__file__).resolve().parents[2]
POLICIES = json.loads((ROOT / "results" / "eolie_mechanism_closure.json").read_text())["selected"]


def _rule(q: dict) -> Rule:
    return Rule(q["kind"], float(q["rho"]), float(q["k_pi"]), float(q["k_x"]),
                int(q.get("window", 12)), float(q.get("decay", 11 / 13)))


@pytest.mark.parametrize("q", POLICIES, ids=lambda q: q["kind"])
@pytest.mark.parametrize("inheritance", ["actual", "shadow"])
def test_full_rationality_reproduces_baseline_floor_engine(q: dict, inheritance: str) -> None:
    base = FloorEngine(q, 0.95, inheritance).solve(8.0)
    hyb = HybridFloorEngine(Beliefs(), _rule(q), 0.95, inheritance).solve(8.0)
    assert base.status == hyb.status == "converged"
    assert np.max(abs(base.outcomes - hyb.outcomes)) < 1e-12
    assert metrics(hyb)["loss"] == pytest.approx(metrics(base)["loss"], rel=1e-10)


def test_hybrid_episode_satisfies_infinite_horizon_equations() -> None:
    q = POLICIES[-1]
    sol = HybridFloorEngine(Beliefs(0.6, 0.7), _rule(q), 0.95, "shadow").solve(8.0)
    assert sol.status == "converged"
    assert max(v for k, v in sol.diagnostics.items() if k.endswith("residual")) < 1e-10
    assert sol.binding.any()


def test_spell_search_agrees_with_iteration_when_it_converges() -> None:
    q = POLICIES[0]
    eng = HybridFloorEngine(Beliefs(), _rule(q), 0.95, "actual")
    sol = eng.solve(8.0)
    spells = eng.spell_search(8.0, max_start=2, max_end=30)
    idx = np.flatnonzero(sol.binding)
    assert spells == [(int(idx[0]), int(idx[-1]) + 1)]
