"""Published-benchmark gate: RBA RDP 2025-02 Tables D1 and D2."""

import pytest

from communication_beliefs.bgr import ROBUST_GRID, Economy, aitk, average_loss, loss, optimize


def rel(a: float, b: float) -> float:
    return 100 * (a / b - 1)


def test_table_d1_rows() -> None:
    grid = (Economy(),)
    it = optimize(grid, "IT")
    assert it["psi"] == pytest.approx(11.6, abs=0.05)
    wait = optimize(grid, "WAIT")
    assert wait["psi"] == pytest.approx(8.4, abs=0.05)
    assert wait["gamma"] == pytest.approx(0.52, abs=0.005)
    assert rel(wait["loss"], it["loss"]) == pytest.approx(-6.6, abs=0.05)
    plt = optimize(grid, "PLT")
    assert rel(plt["loss"], it["loss"]) == pytest.approx(6.6, abs=0.05)
    for years, psi, printed in [(1, 21.5, 7.7), (2, 13.0, 48.8), (5, 31.3, 96.5)]:
        v = loss(Economy(), **aitk(psi, years))
        assert rel(v, it["loss"]) == pytest.approx(printed, abs=0.1)


def test_table_d2_rows() -> None:
    it = optimize(ROBUST_GRID, "IT")
    assert it["psi"] == pytest.approx(13.7, abs=0.05)
    wait = optimize(ROBUST_GRID, "WAIT")
    assert rel(wait["loss"], it["loss"]) == pytest.approx(-8.1, abs=0.05)
    assert wait["gamma"] == pytest.approx(0.56, abs=0.005)
    plt = optimize(ROBUST_GRID, "PLT")
    assert rel(plt["loss"], it["loss"]) == pytest.approx(4.2, abs=0.05)
    for years, psi, printed in [(1, 19.9, 9.7), (2, 7.4, 136.1), (5, 1.2, 535.6)]:
        v = average_loss(ROBUST_GRID, **aitk(psi, years))
        assert rel(v, it["loss"]) == pytest.approx(printed, abs=1.0)
