import math

import pytest
from figures.ode_model_ref import damped_pendulum
from figures.ode_phase import (
    NotASaddleError,
    eigen_line,
    jacobian,
    linear,
    orbit,
    orbits,
    real_eigen,
    separatrices,
)
from figures.ode_phase_model import competition
from figures.ode_plot import State
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, points

PLOT = Plot(0, 0, 100, 100, (-1.0, 1.0), (-1.0, 1.0))


def test_linear_applies_the_matrix() -> None:
    f = linear(((1.0, 2.0), (3.0, 4.0)))
    assert f(0.0, (1.0, -1.0)) == (-1.0, -1.0)


def test_orbit_goes_forward_and_backward() -> None:
    f = linear(((-1.0, 0.0), (0.0, -1.0)))
    ahead = orbit(f, (1.0, 1.0), 0.01, 100)
    back = orbit(f, (1.0, 1.0), -0.01, 100)
    assert len(ahead) == 101
    assert ahead[-1][0] == pytest.approx(math.exp(-1.0), rel=1e-8)
    assert back[-1][1] == pytest.approx(math.e, rel=1e-8)


def test_real_eigen_of_a_saddle() -> None:
    eig = real_eigen(((1.0, 2.0), (2.0, 1.0)))
    assert [lam for lam, _v in eig] == [-1.0, 3.0]
    (_l1, v1), (_l2, v2) = eig
    assert v1 == pytest.approx((-1 / math.sqrt(2), 1 / math.sqrt(2)), abs=1e-9) or v1 == (
        pytest.approx((1 / math.sqrt(2), -1 / math.sqrt(2)), abs=1e-9))
    assert abs(v2[0]) == pytest.approx(abs(v2[1]), abs=1e-9)


def test_real_eigen_handles_diagonal_and_complex() -> None:
    eig = real_eigen(((-2.0, 0.0), (0.0, -2.0)))
    assert [v for _l, v in eig] == [(1.0, 0.0), (0.0, 1.0)]
    assert real_eigen(((0.0, -4.0), (1.0, 0.0))) == []


def test_jacobian_of_the_damped_pendulum() -> None:
    (a, b), (c, d) = jacobian(damped_pendulum, (0.0, 0.0))
    assert (a, b, c, d) == pytest.approx((0.0, 1.0, -9.81, -0.5), abs=1e-6)
    (a, b), (c, d) = jacobian(damped_pendulum, (math.pi, 0.0))
    assert (a, b, c, d) == pytest.approx((0.0, 1.0, 9.81, -0.5), abs=1e-6)


def test_separatrices_of_the_competition_saddle() -> None:
    branches = separatrices(competition, (1.0, 1.0), 0.01, 3000)
    assert [stable for stable, _p in branches].count(True) == 2
    ends = sorted(p[-1] for s, p in branches if not s)
    assert [math.dist(e, n) for e, n in zip(ends, ((0.0, 2.0), (3.0, 0.0)), strict=True)] == (
        pytest.approx([0.0, 0.0], abs=1e-3))
    assert all(path[0] == (1.0, 1.0) for _s, path in branches)


def test_separatrices_refuse_a_node() -> None:
    with pytest.raises(NotASaddleError):
        separatrices(competition, (3.0, 0.0), 0.01, 10)


def test_separatrices_refuse_a_focus() -> None:
    def focus(_t: float, y: State) -> State:
        return (-y[0] - y[1], y[0] - y[1])

    with pytest.raises(NotASaddleError):
        separatrices(focus, (0.0, 0.0), 0.01, 10)


def test_eigen_line_crosses_the_whole_plot() -> None:
    c = Canvas(100, 100)
    eigen_line(c, PLOT, (0.0, 0.0), (1.0, 1.0))
    line = points(elements(c, "polyline")[0])
    assert line[0] == pytest.approx((0.0, 100.0)) and line[-1] == pytest.approx((100.0, 0.0))


def test_orbits_draw_one_line_and_arrow_each() -> None:
    c = Canvas(100, 100)
    paths = [[(-0.5, y), (0.0, y), (0.5, y)] for y in (-0.5, 0.0, 0.5)]
    orbits(c, PLOT, paths, arrow_at=0.5)
    assert len(elements(c, "polygon")) == 3            # una punta por trayectoria
    assert len(elements(c, "polyline")) >= 3
