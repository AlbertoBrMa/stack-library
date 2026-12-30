import pytest
from figures.la_logplot import NonPositiveError
from figures.ode_num_plot import CROSS_PX, cross, log_steps
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, points

PLOT = Plot(0, 0, 100, 100, (0.0, 1.0), (0.0, 1.0))


def test_cross_draws_two_diagonals_through_the_point() -> None:
    c = Canvas(100, 100)
    cross(c, PLOT, 0.5, 0.5)
    lines = [points(line) for line in elements(c, "polyline")]
    assert lines == [
        [(50 + CROSS_PX, 50 - CROSS_PX), (50 - CROSS_PX, 50 + CROSS_PX)],
        [(50 - CROSS_PX, 50 - CROSS_PX), (50 + CROSS_PX, 50 + CROSS_PX)],
    ]


def test_cross_uses_the_given_color() -> None:
    c = Canvas(100, 100)
    cross(c, PLOT, 0.2, 0.8, color="red")
    assert all(line.get("stroke") == "red" for line in elements(c, "polyline"))


def test_log_steps_keeps_t_and_takes_the_exponent_of_h() -> None:
    assert log_steps([(0.0, 1.0), (1.0, 0.01), (1.01, 1000.0)]) == [
        (0.0, 0.0), (1.0, -2.0), (1.01, 3.0)]


def test_log_steps_rejects_a_zero_step() -> None:
    with pytest.raises(NonPositiveError):
        log_steps([(0.0, 0.0)])
