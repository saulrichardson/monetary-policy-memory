"""E7: region points and a floor case at full rationality."""

from __future__ import annotations

from communication_beliefs.episodes import HybridFloorEngine
from communication_beliefs.model import Beliefs, Rule
from communication_beliefs.regions import _case, region_points


def test_region_points_cover_declared_regions_once() -> None:
    pts = region_points()
    keys = [(a, b) for a, b, _ in pts]
    assert len(keys) == len(set(keys)) == 37  # 16 + 16 - 4 shared + 9
    shared = {(a, b): r for a, b, r in pts}
    assert "|" in shared[(0.3, 0.2)]  # households and told-directly overlap at lam = .3
    assert "benchmark" in shared[(1.0, 1.0)]


def test_case_matches_iteration_and_existence_at_full_rationality() -> None:
    eng = HybridFloorEngine(Beliefs(1.0, 1.0, 0.08, 0.95),
                            Rule("current", 1.0, 0.57, 0.11, 13, 11 / 13), 0.95, "shadow")
    rec = _case(eng, 6.0, time_limit=30.0)
    assert rec["status"] == "converged"
    assert rec["existence"] == "exists"
    assert rec["eq0_verified"]
    assert abs(rec["eq0_loss"] - rec["loss"]) < 1e-9


def test_stalled_search_is_killed_and_reported_inconclusive() -> None:
    from dataclasses import asdict

    from communication_beliefs.regions import _run_searches

    rule = Rule("current", 1.0, 0.57, 0.11, 13, 11 / 13)
    spec = {"key": "k", "lam": 1.0, "lam_i": 1.0, "gain": 0.08, "rule": asdict(rule),
            "persistence": 0.95, "inheritance": "shadow", "depth": 6.0,
            "time_limit": 30.0, "known": None}
    out = _run_searches([spec], workers=1, wall=0.05)
    assert out["k"]["existence"] == "inconclusive"
    assert out["k"]["solver_killed"]
