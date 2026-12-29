import math

import pytest
from figures.em_model_laplace import (
    CENTER_EXACT,
    Method,
    Solution,
    box,
    box_series,
    box_solution,
    center_errors,
    optimal_omega,
    sweep,
)


def linear() -> Solution:
    """V = 2x + 3y en una rejilla no uniforme: la interpolación bilineal la reproduce exacta."""
    xs = (0.0, 0.1, 0.5, 1.0, 2.0)
    ys = (0.0, 0.3, 1.0)
    return Solution(xs, ys, tuple(tuple(2 * x + 3 * y for y in ys) for x in xs))


def test_bilinear_interpolation_and_field_are_exact_for_a_linear_potential() -> None:
    sol = linear()
    assert sol.at(0.7, 0.4) == pytest.approx(2 * 0.7 + 3 * 0.4)
    assert sol.field(1.3, 0.8) == pytest.approx((-2.0, -3.0))


def test_points_outside_the_grid_use_the_nearest_cell() -> None:
    sol = linear()
    assert sol.at(2.5, 0.0) == pytest.approx(5.0)       # extrapola la última celda


def test_box_has_the_lid_at_one_volt_without_corners() -> None:
    v = box(4)
    assert [v[i][4] for i in range(5)] == [0.0, 1.0, 1.0, 1.0, 0.0]
    assert all(v[i][j] == 0.0 for i in range(5) for j in range(4))


def test_jacobi_and_gauss_seidel_differ_in_the_first_sweep() -> None:
    jacobi, seidel = box(4), box(4)
    sweep(jacobi, Method.JACOBI)
    sweep(seidel, Method.GAUSS_SEIDEL)
    assert jacobi[2][3] == pytest.approx(0.25)
    assert seidel[2][3] > jacobi[2][3]                   # ya usa el vecino recién calculado


def test_young_omega_matches_the_chapter() -> None:
    assert optimal_omega(32) == pytest.approx(1.82, abs=0.005)
    assert 1 < optimal_omega(8) < optimal_omega(64) < 2


def test_sor_converges_much_faster_than_gauss_seidel_and_jacobi() -> None:
    first_below = {
        method: next(k for k, e in enumerate(center_errors(16, method, 800)) if e < 1e-6)
        for method in Method
    }
    assert first_below[Method.SOR] * 4 < first_below[Method.GAUSS_SEIDEL]
    assert first_below[Method.GAUSS_SEIDEL] < first_below[Method.JACOBI]


def test_discrete_centre_is_exactly_a_quarter() -> None:
    sol = box_solution(16, 1e-10)
    assert sol.at(0.5, 0.5) == pytest.approx(CENTER_EXACT, abs=1e-8)


def test_fixed_sweeps_reproduce_the_tolerance_cut() -> None:
    v, needed = box(16), 1
    while sweep(v, Method.SOR, optimal_omega(16)) >= 1e-8:
        needed += 1
    assert box_solution(16, 1e9, needed) == box_solution(16, 1e-8)
    assert box_solution(16, 1e-8, 0).v == tuple(tuple(row) for row in box(16))


def test_series_matches_the_chapter_and_the_symmetry() -> None:
    assert round(box_series(0.25, 0.75), 6) == 0.432028
    assert box_series(0.5, 0.5) == pytest.approx(CENTER_EXACT, abs=1e-9)
    assert box_series(0.3, 1e-9) == pytest.approx(0.0, abs=1e-6)
    assert not math.isnan(box_series(0.5, 1.0))
