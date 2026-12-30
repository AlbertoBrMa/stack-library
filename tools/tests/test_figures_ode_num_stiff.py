import math

import pytest
from figures.em_fields import Grid
from figures.ode_model_ref import robertson
from figures.ode_num_rk import DORMAND_PRINCE
from figures.ode_num_stiff import (
    NewtonError,
    bdf2_locus,
    filter_fast_eigenvalue,
    filter_rhs,
    geometric_run,
    implicit_euler_step,
    r_euler,
    r_rk4,
    r_tableau,
    real_boundary,
    robertson_jacobian,
    stable_outline,
    thin_out,
)


def test_dormand_prince_stability_matches_exponential_to_fifth_order() -> None:
    r = r_tableau(DORMAND_PRINCE)
    z = 0.01
    assert abs(r(z) - math.exp(z)) < 1e-13
    assert r_rk4(0.0) == 1 and r_euler(-2.0) == -1


def test_real_boundaries() -> None:
    assert math.isclose(real_boundary(r_euler), -2.0, abs_tol=1e-12)
    assert math.isclose(real_boundary(r_rk4), -2.785, abs_tol=1e-3)
    assert math.isclose(real_boundary(r_tableau(DORMAND_PRINCE)), -3.307, abs_tol=1e-3)


def test_euler_outline_is_the_unit_circle_around_minus_one() -> None:
    lines = stable_outline(r_euler, Grid(-2.5, 0.5, -1.5, 1.5, 61, 61))
    assert len(lines) == 1
    assert all(abs(abs(complex(x, y) + 1) - 1) < 2e-3 for x, y in lines[0])


def test_bdf2_locus_passes_through_zero_and_four() -> None:
    assert bdf2_locus(0.0) == (0.0, 0.0)
    x, y = bdf2_locus(math.pi)
    assert math.isclose(x, 4.0) and abs(y) < 1e-8


def test_filter_eigenvalue_and_equilibrium() -> None:
    assert math.isclose(filter_fast_eigenvalue(), -10010.0, rel_tol=1e-6)
    assert filter_rhs(0.0, (5.0, 5.0)) == (0.0, 0.0)


def test_implicit_euler_on_decay_is_one_over_one_minus_z() -> None:
    def decay(_t: float, y: tuple[float, ...]) -> tuple[float, ...]:
        return (-1000.0 * y[0],)

    y = implicit_euler_step(decay, lambda _t, _y: [[-1000.0]], 0.0, (1.0,), 1.0)
    assert math.isclose(y[0], 1 / 1001)


def test_newton_failure_raises() -> None:
    with pytest.raises(NewtonError):
        implicit_euler_step(lambda _t, y: (y[0] ** 2 + 1,), lambda _t, y: [[2 * y[0]]],
                            0.0, (0.0,), 10.0)


def test_robertson_run_conserves_mass() -> None:
    run = geometric_run(robertson, robertson_jacobian, (1.0, 0.0, 0.0), 1e-6, 1.2, 40.0)
    assert math.isclose(run[-1][0], 40.0)
    assert all(abs(sum(y) - 1) < 1e-13 for _, y in run)
    assert 0.70 < run[-1][1][0] < 0.73


def test_thin_out_keeps_the_last_point() -> None:
    values = [(float(k), 0.0) for k in range(10)]
    assert thin_out(values, 4) == [(0.0, 0.0), (4.0, 0.0), (8.0, 0.0), (9.0, 0.0)]
