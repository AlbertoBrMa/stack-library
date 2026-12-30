import math
from fractions import Fraction

import pytest
from figures.ode_first_rk import (
    EULER,
    RK4,
    TABLEAUS,
    StepsError,
    final_error,
    rk_solve,
    rk_step,
)
from figures.ode_plot import State, rk4_step


def decay(_t: float, y: State) -> State:
    return (-y[0],)


def spring(_t: float, y: State) -> State:
    return (y[1], -y[0])


def test_tableaus_are_consistent() -> None:
    for tableau in TABLEAUS:
        assert sum(tableau.b) == 1
        for ci, row in zip(tableau.c, tableau.a, strict=True):
            assert sum(row, Fraction(0)) == ci


def test_rk4_step_is_the_taylor_polynomial() -> None:
    h = 0.1
    taylor = sum((-h) ** k / math.factorial(k) for k in range(5))
    assert rk_solve(RK4, decay, 0.0, (1.0,), h, 1)[0] == pytest.approx(taylor, rel=1e-15)


def test_errors_shrink_with_the_order() -> None:
    exact = (math.cos(2.0), -math.sin(2.0))
    ratio = final_error(EULER, spring, 0.0, (1.0, 0.0), 2.0, 40, exact) / final_error(
        EULER, spring, 0.0, (1.0, 0.0), 2.0, 80, exact)
    assert ratio == pytest.approx(2.0, abs=0.1)
    ratio4 = final_error(RK4, spring, 0.0, (1.0, 0.0), 2.0, 40, exact) / final_error(
        RK4, spring, 0.0, (1.0, 0.0), 2.0, 80, exact)
    assert ratio4 == pytest.approx(16.0, abs=0.5)


def test_needs_a_step() -> None:
    with pytest.raises(StepsError):
        rk_solve(EULER, decay, 0.0, (1.0,), 1.0, 0)


def test_rk4_tableau_runs_through_the_shared_rk4_step() -> None:
    y0 = (1.0, 0.0)
    assert rk_step(RK4, spring, 0.0, y0, 0.3) == rk4_step(spring, 0.0, y0, 0.3)
