import itertools
import math

import pytest
from figures.calc_vector import loop_arrow, param_curve, polyline
from figures.calc_vector_fit import (
    SAMPLES,
    SingularNormalsError,
    cost,
    descent_path,
    gauss_newton_path,
    gauss_newton_step,
    gradient,
    jacobian_row,
    measurements,
)
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, number, points

PLOT = Plot(0, 0, 100, 100, (0.0, 1.0), (0.0, 1.0))


def test_loop_arrow_runs_counterclockwise_on_screen_and_ends_with_a_head() -> None:
    c = Canvas(100, 100)
    loop_arrow(c, 50, 50, 10, start=0.0, sweep=90.0)
    (shaft,) = elements(c, "polyline")
    assert points(shaft)[0] == pytest.approx((60, 50))      # 90° matemáticos: arriba en pantalla
    assert len(elements(c, "polygon")) == 1


def test_curves_use_plot_coordinates() -> None:
    c = Canvas(100, 100)
    param_curve(c, PLOT, lambda t: (t, t), 0.0, 1.0)
    line = points(elements(c, "polyline")[0])
    assert line[0] == (0, 100) and line[-1] == (100, 0)
    polyline(c, PLOT, [(0.0, 0.0), (0.5, 0.25)], dots=True)
    circles = elements(c, "circle")
    assert len(circles) == 2
    assert (number(circles[1], "cx"), number(circles[1], "cy")) == (50, 75)


def test_measurements_are_those_of_chapter_26() -> None:
    data = measurements()
    assert len(data) == SAMPLES
    assert data[0][1] == pytest.approx(0.043293619895096475, abs=1e-12)
    assert data[-1] == pytest.approx((4.0, 4.823727349792301), abs=1e-12)


def test_gradient_and_jacobian_match_finite_differences() -> None:
    data, h = measurements(), 1e-6
    gv, gt = gradient(4.0, 0.8, data)
    dv = (cost(4 + h, 0.8, data) - cost(4 - h, 0.8, data)) / (2 * h)
    dt = (cost(4, 0.8 + h, data) - cost(4, 0.8 - h, data)) / (2 * h)
    assert (gv, gt) == pytest.approx((dv, dt), abs=1e-6)
    jv, jt = jacobian_row(0.5, 5.0, 1.1)
    assert jv == pytest.approx(1 - math.exp(-0.5 / 1.1))
    assert jt == pytest.approx(-5.0 * 0.5 / 1.1**2 * math.exp(-0.5 / 1.1))


def test_both_methods_reach_the_fit_of_chapter_26() -> None:
    data = measurements()
    v_gn, tau_gn = gauss_newton_path(data, (4.0, 0.5), 8)[-1]
    assert (round(v_gn, 4), round(tau_gn, 4)) == (4.9997, 1.1063)
    path = descent_path(data, (4.0, 0.5), 0.3, 300)
    assert path[-1] == pytest.approx((v_gn, tau_gn), abs=1e-8)
    costs = [cost(v, t, data) for v, t in path]
    assert all(b <= a + 1e-12 for a, b in itertools.pairwise(costs))


def test_singular_normals_raise() -> None:
    with pytest.raises(SingularNormalsError):
        gauss_newton_step([(0.0, 0.0), (0.0, 0.1)], 5.0, 1.0)
