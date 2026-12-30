import pytest
from figures.la_vec import (
    LETTER_F,
    FramedPlane,
    WindowError,
    angle_arc,
    right_angle_mark,
    shape_image,
    shape_outline,
)
from figures.svg import Canvas
from grid_svg import elements, points, texts


def test_window_must_contain_the_origin() -> None:
    with pytest.raises(WindowError):
        FramedPlane.window(0, 0, 10, (1.0, 4.0), (-1.0, 1.0))


def test_px_matches_the_origin_and_scale() -> None:
    plane = FramedPlane.window(50, 200, 20, (-1.0, 5.0), (-1.0, 4.0))
    assert plane.px((2.0, 3.0)) == pytest.approx((90, 140))


def test_axes_only_mark_ticks_inside_the_window() -> None:
    c = Canvas(300, 300)
    FramedPlane.window(50, 200, 20, (-1.0, 5.0), (-1.0, 4.0)).axes(c)
    labels = texts(c)
    assert "5" in labels and "\N{MINUS SIGN}1" in labels and "\N{MINUS SIGN}2" not in labels


def test_line_through_is_clipped_to_the_window() -> None:
    c = Canvas(300, 300)
    plane = FramedPlane.window(50, 200, 20, (-1.0, 5.0), (-1.0, 4.0))
    plane.line_through(c, (0.0, 0.0), (1.0, 1.0))
    (start, end), = (points(e) for e in elements(c, "polyline"))
    assert start == pytest.approx(plane.px((-1.0, -1.0)))
    assert end == pytest.approx(plane.px((4.0, 4.0)))


def test_right_angle_mark_is_a_corner_of_a_square() -> None:
    c = Canvas(300, 300)
    plane = FramedPlane.window(0, 100, 10, (0.0, 5.0), (0.0, 5.0))
    right_angle_mark(plane, c, (1.0, 1.0), (1.0, 0.0), (0.0, 2.0), 0.5)
    corner = [v for p in points(elements(c, "polyline")[0]) for v in p]
    expected = [v for p in ((1.5, 1.0), (1.5, 1.5), (1.0, 1.5)) for v in plane.px(p)]
    assert corner == pytest.approx(expected)


def test_angle_arc_returns_the_middle_of_the_arc() -> None:
    c = Canvas(300, 300)
    plane = FramedPlane.window(0, 100, 10, (0.0, 5.0), (0.0, 5.0))
    mid = angle_arc(plane, c, (1.0, 0.0), (0.0, 1.0), 2.0)
    assert mid == pytest.approx((2 ** 0.5, 2 ** 0.5))
    assert len(elements(c, "polyline")) == 1


def test_shape_image_applies_the_matrix_to_every_vertex() -> None:
    c = Canvas(300, 300)
    plane = FramedPlane.window(0, 100, 10, (0.0, 5.0), (0.0, 5.0))
    square = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
    shape_image(plane, c, ((2.0, 0.0), (0.0, 3.0)), square)
    corners = [v for p in points(elements(c, "polygon")[0]) for v in p]
    expected = [v for p in ((0.0, 0.0), (2.0, 0.0), (2.0, 3.0), (0.0, 3.0)) for v in plane.px(p)]
    assert corners == pytest.approx(expected)


def test_shape_outline_closes_the_letter_f() -> None:
    c = Canvas(300, 300)
    shape_outline(FramedPlane.window(0, 100, 10, (0.0, 5.0), (0.0, 5.0)), c)
    outline = points(elements(c, "polyline")[0])
    assert len(outline) == len(LETTER_F) + 1 and outline[0] == outline[-1]
