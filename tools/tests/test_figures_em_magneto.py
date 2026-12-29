import math

import pytest
from figures.em_magneto import Section, axis, closed_line, draw_lines, full_line, inside, winding
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, points

PLOT = Plot(0, 0, 200, 200, (-1.0, 1.0), (-1.0, 1.0))


def rotation(x: float, y: float) -> tuple[float, float]:
    return -y, x


def uniform(x: float, y: float) -> tuple[float, float]:
    return 1.0, 0.0


def test_winding_draws_a_box_and_its_current_mark() -> None:
    c = Canvas(200, 200)
    winding(c, PLOT, Section(0.0, 0.0, 0.2, 0.4, into=True))
    rect = elements(c, "rect")[0]
    assert float(rect.get("width", "0")) == pytest.approx(20)
    assert float(rect.get("height", "0")) == pytest.approx(40)
    assert len(elements(c, "circle")) == 1


def test_axis_is_a_dashed_line_between_two_points() -> None:
    c = Canvas(200, 200)
    axis(c, PLOT, (-1.0, 0.0), (1.0, 0.0))
    line = elements(c, "polyline")[0]
    assert points(line) == [(0.0, 100.0), (200.0, 100.0)]
    assert line.get("stroke-dasharray") is not None


def test_inside_stops_outside_the_plot_range() -> None:
    stop = inside(PLOT)
    assert not stop(0.5, 0.5)
    assert stop(1.5, 0.0)


def test_a_circular_field_line_closes_on_its_start() -> None:
    line = closed_line(rotation, (0.5, 0.0), step=0.01, steps=2000, stop=inside(PLOT))
    assert line[-1] == (0.5, 0.0)
    assert 300 < len(line) < 330             # una vuelta de 2π·0,5 en pasos de 0,01


def test_an_open_line_is_traced_both_ways() -> None:
    line = full_line(uniform, (0.0, 0.2), step=0.05, steps=100, stop=inside(PLOT))
    xs = [p[0] for p in line]
    assert xs[0] < -0.95 and xs[-1] > 0.95
    assert all(math.isclose(p[1], 0.2) for p in line)


def test_draw_lines_draws_one_line_and_one_arrowhead_per_seed() -> None:
    c = Canvas(200, 200)
    draw_lines(c, PLOT, rotation, [(0.3, 0.0), (0.6, 0.0)], step=0.02, steps=1000)
    assert len(elements(c, "polygon")) == 2
