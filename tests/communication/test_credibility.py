"""Tests for regime abandonment inside floor episodes under hybrid beliefs."""

import json
from pathlib import Path

import numpy as np
import pytest

from communication_beliefs.credibility import HybridCredibilityEngine, _practical_rules
from communication_beliefs.model import Beliefs
from eolie.credibility import CredibilityEngine, metrics

ROOT = Path(__file__).resolve().parents[2]
SEL = json.loads((ROOT / "results" / "eolie_memory_design_selected.json").read_text())
KEYS = ("kind", "rho", "k_pi", "k_x", "window", "decay")
POLICIES = [{k: q[k] for k in KEYS} for q in SEL["practical_selected"]]
FALLBACK = next(q for q in POLICIES if q["kind"] == "current")
RULES, FRULE = _practical_rules()


@pytest.mark.parametrize("kind", ["current", "geometric"])
@pytest.mark.parametrize("hazard", [0.0, 0.05])
def test_full_rationality_reproduces_baseline_credibility(kind: str, hazard: float) -> None:
    q = next(p for p in POLICIES if p["kind"] == kind)
    base = CredibilityEngine(q, FALLBACK, inheritance="shadow", hazard=hazard).solve()
    hyb = HybridCredibilityEngine(Beliefs(), RULES[kind], FRULE, inheritance="shadow",
                                  hazard=hazard).solve()
    assert base.status == hyb.status == "converged"
    assert np.max(abs(base.outcomes - hyb.outcomes)) < 1e-12
    assert np.max(abs(base.branches - hyb.branches)) < 1e-12
    assert metrics(hyb)["expected_loss"] == pytest.approx(metrics(base)["expected_loss"],
                                                          rel=1e-10)


def test_fallback_announced_is_hazard_invariant_under_hybrid_beliefs() -> None:
    b = Beliefs(0.9, 1.0)
    losses = [metrics(HybridCredibilityEngine(b, FRULE, FRULE, inheritance="actual",
                                              hazard=h).solve(6.0))["expected_loss"]
              for h in (0.0, 0.1)]
    assert losses[0] == pytest.approx(losses[1], rel=1e-10)


def test_hybrid_tree_passes_independent_checks() -> None:
    sol = HybridCredibilityEngine(Beliefs(0.9, 1.0), RULES["geometric"], FRULE,
                                  inheritance="shadow", hazard=0.05).solve(6.0)
    assert sol.status == "converged"
    assert max(v for k, v in sol.diagnostics.items() if k.endswith("residual")) < 1e-10


def test_checks_pass_with_learned_rate_expectations() -> None:
    sol = HybridCredibilityEngine(Beliefs(1.0, 0.8), RULES["geometric"], FRULE,
                                  inheritance="shadow", hazard=0.05).solve(6.0)
    assert sol.status == "converged"
    assert sol.diagnostics["private_equation_residual"] < 1e-10
