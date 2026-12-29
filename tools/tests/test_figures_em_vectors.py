import math

import pytest
from figures.em_vectors import (
    DEPTH,
    Oblique,
    arc_arrow,
    arrow3,
    axes3,
    circle_points,
    label3,
    path3,
)
from figures.svg import Canvas
from grid_svg import elements, points, texts

PROJ = Oblique((100.0, 100.0), 50.0)


def test_y_goes_right_and_z_goes_up() -> None:
    assert PROJ.px((0.0, 0.0, 0.0)) == (100.0, 100.0)
    assert PROJ.px((0.0, 1.0, 0.0)) == pytest.approx((150.0, 100.0))
    assert PROJ.px((0.0, 0.0, 1.0)) == pytest.approx((100.0, 50.0))


def test_x_comes_out_down_and_to_the_left_shortened() -> None:
    x, y = PROJ.px((1.0, 0.0, 0.0))
    assert x < 100.0 and y > 100.0
    assert math.hypot(x - 100.0, y - 100.0) == pytest.approx(DEPTH * 50.0)


def test_projection_is_linear() -> None:
    a, b = (0.3, -1.2, 2.0), (1.1, 0.4, -0.5)
    total = tuple(p + q for p, q in zip(a, b, strict=True))
    pa, pb, pt = PROJ.px(a), PROJ.px(b), PROJ.px((total[0], total[1], total[2]))
    assert pt[0] - 100.0 == pytest.approx((pa[0] - 100.0) + (pb[0] - 100.0))
    assert pt[1] - 100.0 == pytest.approx((pa[1] - 100.0) + (pb[1] - 100.0))


def test_circle_points_stay_on_the_circle_and_cover_the_arc() -> None:
    pts = circle_points((1.0, 2.0, 3.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), 2.0, 0.0, math.pi, 8)
    assert len(pts) == 9
    for x, y, z in pts:
        assert math.hypot(x - 1.0, y - 2.0) == pytest.approx(2.0)
        assert z == 3.0
    assert pts[0] == pytest.approx((3.0, 2.0, 3.0))
    assert pts[-1] == pytest.approx((-1.0, 2.0, 3.0))


def test_circle_points_never_has_fewer_than_two_steps() -> None:
    origin, u, v = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
    assert len(circle_points(origin, u, v, 1.0, 0.0, 1.0, 0)) == 3


def test_axes_draw_three_arrows_with_their_names() -> None:
    c = Canvas(200, 200)
    axes3(c, PROJ, 1.5)
    assert texts(c) == ["x", "y", "z"]
    assert len(elements(c, "polyline")) == 3


def test_path_arrow_and_label_use_the_projection() -> None:
    c = Canvas(200, 200)
    path3(c, PROJ, [(0.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
    arrow3(c, PROJ, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    label3(c, PROJ, (0.0, 1.0, 0.0), "P", offset=(4.0, -4.0))
    lines = elements(c, "polyline")
    assert points(lines[0]) == [(100.0, 100.0), (150.0, 100.0)]
    shaft_end = points(lines[1])[-1]
    assert shaft_end[0] == 100.0 and 50.0 <= shaft_end[1] < 100.0   # la punta tapa el final
    label = elements(c, "text")[0]
    assert (float(label.get("x", "nan")), float(label.get("y", "nan"))) == (154.0, 96.0)


def test_arc_arrow_ends_in_an_arrow_head() -> None:
    c = Canvas(200, 200)
    arc = circle_points((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 1.0, 0.0, math.pi / 2)
    arc_arrow(c, PROJ, arc)
    assert len(elements(c, "polyline")) == 2
    assert elements(c, "polygon") or elements(c, "path")
