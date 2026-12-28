import pytest
from figures.grid_model_flow import (
    P_SPEC,
    POS,
    Q_SPEC,
    SLACK,
    NoConvergenceError,
    newton,
    powers,
    pv_curve,
    solve,
    ybus,
)


def test_ybus_is_symmetric_and_drops_lines_out_of_service() -> None:
    y = ybus()
    assert all(y[i][k] == y[k][i] for i in range(len(y)) for k in range(len(y)))
    n1, n2 = POS["N1"], POS["N2"]
    assert y[n1][n2] != 0
    assert ybus(out=("L12",))[n1][n2] == 0
    assert ybus({"N2": 0.63})[n2][n2] - y[n2][n2] == pytest.approx(0.63j)


def test_specified_powers_come_from_the_reference_data() -> None:
    assert P_SPEC == {"N2": -2.0, "N4": -1.5, "N5": -1.0, "G3": 1.5}
    assert Q_SPEC == {"N2": -0.8, "N4": -0.5, "N5": -0.4}
    assert SLACK == "G1"


def test_powers_are_zero_on_a_flat_start() -> None:
    p, q = powers(ybus(), [1.0] * 7, [0.0] * 7)
    assert sum(p) == pytest.approx(0, abs=1e-12)
    assert all(abs(v) < 1 for v in q)


def test_solve_and_newton_on_small_systems() -> None:
    assert solve([[0.0, 2.0], [1.0, 1.0]], [4.0, 3.0]) == pytest.approx([1.0, 2.0])
    assert newton(lambda x: [x[0] ** 2 - 2], [1.0]) == pytest.approx([2 ** 0.5])
    with pytest.raises(NoConvergenceError):
        newton(lambda x: [x[0] ** 2 + 1], [1.0])


def test_pv_curve_reaches_the_chapter_noses() -> None:
    without = pv_curve(ybus(), [1.0 - 0.01 * k for k in range(61)])
    with_cap = pv_curve(ybus({"N2": 0.63}), [1.04 - 0.01 * k for k in range(65)])
    nose, nose_cap = max(without), max(with_cap)
    assert nose[0] == 652.6 and nose[1] == pytest.approx(0.61)
    assert nose_cap[0] == 671.2 and nose_cap[1] == pytest.approx(0.63)
    assert without[0] == (99.5, 1.0)
