import math

import pytest
from figures.em_fields import (
    Grid,
    arrow_grid,
    charge,
    contour,
    current_mark,
    draw_line,
    field_line,
    join,
)
from figures.em_model_constants import C0, EPS0, ETA0, MU0
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, points

PLOT = Plot(0, 0, 200, 200, (-1.0, 1.0), (-1.0, 1.0))


def radial(x: float, y: float) -> tuple[float, float]:
    r3 = math.hypot(x, y) ** 3
    return (x / r3, y / r3) if r3 else (0.0, 0.0)


def test_constants_are_consistent_with_c() -> None:
    assert 1 / math.sqrt(MU0 * EPS0) == pytest.approx(C0, rel=1e-9)
    assert abs(ETA0 - 376.730) < 1e-3
    assert MU0 / (4e-7 * math.pi) == pytest.approx(1, abs=1e-9)


def test_grid_covers_its_corners() -> None:
    g = Grid(-1, 1, 0, 2, 3, 5)
    assert g.xs() == [-1, 0, 1]
    assert g.ys()[0] == 0 and g.ys()[-1] == 2 and len(g.ys()) == 5


def test_arrows_point_along_the_field_and_skip_zeros() -> None:
    c = Canvas(200, 200)
    arrow_grid(c, PLOT, radial, Grid(-1, 1, -1, 1, 3, 3))
    lines = elements(c, "polyline")
    assert len(lines) == 8                       # el centro tiene campo nulo
    right = next(points(p) for p in lines
                 if points(p)[0][1] == pytest.approx(100) and points(p)[0][0] > 150)
    assert right[1][0] > right[0][0]             # en (1, 0) apunta hacia +x


def test_arrows_never_shrink_below_the_readable_minimum() -> None:
    c = Canvas(200, 200)
    arrow_grid(c, PLOT, lambda x, y: (1e-9 if x < 0 else 1.0, 0.0), Grid(-1, 1, 0, 0.5, 2, 2))
    for line in elements(c, "polyline"):
        (x0, _), (x1, _) = points(line)
        assert x1 > x0                          # el trazo nunca queda detrás de la cola


def test_zero_field_draws_nothing() -> None:
    c = Canvas(200, 200)
    arrow_grid(c, PLOT, lambda x, y: (0.0, 0.0), Grid(-1, 1, -1, 1, 3, 3))
    assert elements(c, "polyline") == []


def test_contour_of_a_cone_is_a_circle() -> None:
    segments = contour(lambda x, y: math.hypot(x, y), Grid(-1, 1, -1, 1, 41, 41), 0.5)
    radii = [math.hypot(*p) for s in segments for p in s]
    assert len(segments) > 20
    assert all(r == pytest.approx(0.5, abs=0.01) for r in radii)


def test_contour_skips_cells_with_singular_values() -> None:
    def cut(x: float, y: float) -> float:
        return math.inf if x == 0 else x
    assert contour(cut, Grid(-1, 1, -1, 1, 3, 3), 0.5) == []


def test_field_line_follows_a_radial_field_until_stopped() -> None:
    line = field_line(radial, (0.1, 0.0), step=0.05, steps=100, stop=lambda x, y: x > 0.9)
    assert all(y == pytest.approx(0.0) for _, y in line)
    assert 0.9 < line[-1][0] < 1.0


def test_field_line_stops_where_the_field_vanishes() -> None:
    assert field_line(lambda x, y: (0.0, 0.0), (0.2, 0.2), step=0.1, steps=10) == [(0.2, 0.2)]


def test_draw_line_adds_an_arrow_and_ignores_single_points() -> None:
    c = Canvas(200, 200)
    draw_line(c, PLOT, [(0, 0)])
    assert elements(c, "polyline") == []
    draw_line(c, PLOT, [(0, 0), (0.5, 0), (1, 0)])
    assert len(elements(c, "polygon")) == 1


def test_charges_and_current_marks() -> None:
    c = Canvas(200, 200)
    charge(c, PLOT, 0, 0, positive=True)
    charge(c, PLOT, 0.5, 0, positive=False)
    assert len(elements(c, "polyline")) == 3      # el más lleva dos trazos y el menos uno
    c = Canvas(50, 50)
    current_mark(c, 10, 10, into=True)
    current_mark(c, 30, 10, into=False)
    assert len(elements(c, "polyline")) == 2 and len(elements(c, "circle")) == 3


def test_join_chains_a_closed_contour_into_one_line() -> None:
    segments = contour(lambda x, y: math.hypot(x, y), Grid(-1, 1, -1, 1, 21, 21), 0.5)
    lines = join(segments)
    assert len(lines) == 1
    assert lines[0][0] == pytest.approx(lines[0][-1])


def test_join_keeps_separate_curves_apart() -> None:
    segments = contour(lambda x, y: x * x, Grid(-1, 1, -1, 1, 11, 11), 0.25)
    assert len(join(segments)) == 2


def test_field_line_stops_instead_of_zigzagging_around_a_null() -> None:
    line = field_line(lambda x, y: (-x, 0.0), (0.25, 0.0), step=0.1, steps=50)
    assert len(line) < 6
    assert all(abs(x) <= 0.25 for x, _ in line)


def test_a_single_sharp_turn_does_not_stop_the_line() -> None:
    def kink(x: float, y: float) -> tuple[float, float]:
        return (1.0, 0.0) if x < 0.5 else (0.0, 1.0)
    line = field_line(kink, (0.0, 0.0), step=0.1, steps=20)
    assert len(line) == 21
