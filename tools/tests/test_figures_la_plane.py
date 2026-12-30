import pytest
from figures.calc_func import AxisNames
from figures.la_plane import (
    IDENTITY,
    VectorPlane,
    apply,
    clip_to_window,
    compose,
    integer_ticks,
    project,
    rounded_arc,
)
from figures.svg import Canvas
from grid_svg import elements, points, texts


def test_apply_multiplies_rows_by_the_vector() -> None:
    assert apply(((2.0, 1.0), (0.0, 3.0)), (1.0, 2.0)) == (4.0, 6.0)


def test_compose_applies_the_right_matrix_first() -> None:
    rotate, shear = ((0.0, -1.0), (1.0, 0.0)), ((1.0, 1.0), (0.0, 1.0))
    v = (2.0, 3.0)
    assert apply(compose(shear, rotate), v) == apply(shear, apply(rotate, v))
    assert compose(shear, rotate) != compose(rotate, shear)


def test_project_drops_the_perpendicular_part() -> None:
    p = project((1.0, 2.0), (3.0, 1.0))
    assert p == pytest.approx((1.5, 0.5))
    assert (1.0 - p[0]) * 3.0 + (2.0 - p[1]) * 1.0 == pytest.approx(0.0, abs=1e-12)


def test_clip_cuts_a_line_to_the_window() -> None:
    piece = clip_to_window((0.0, 0.0), (1.0, 1.0), (-1.0, 3.0), (-2.0, 2.0))
    assert piece == ((-1.0, -1.0), (2.0, 2.0))


def test_clip_misses_a_horizontal_line_outside() -> None:
    assert clip_to_window((0.0, 5.0), (1.0, 5.0), (-1.0, 3.0), (-2.0, 2.0)) is None


def test_integer_ticks_skip_zero_and_stay_inside() -> None:
    assert integer_ticks((-1.5, 3.2), 1.0) == [-1.0, 1.0, 2.0, 3.0]
    assert integer_ticks((-3.0, 3.0), 1.5) == [-3.0, -1.5, 1.5, 3.0]


def test_rounded_arc_rounds_every_coordinate() -> None:
    quarter = rounded_arc(1.0, 0.0, 1.5707963267948966, 2)
    assert quarter[0] == (1.0, 0.0) and quarter[-1] == (0.0, 1.0)
    assert quarter[1] == (0.707106781, 0.707106781)


def test_px_puts_y_upwards_with_the_same_scale() -> None:
    plane = VectorPlane(100, 100, 20, 3)
    assert plane.px((1.0, 2.0)) == pytest.approx((120, 60))


def test_axes_are_named_x_and_y() -> None:
    c = Canvas(200, 200)
    VectorPlane(100, 100, 20, 3).axes(c)
    labels = texts(c)
    assert "x" in labels and "y" in labels and "Re" not in labels
    assert labels.count("1") == 2


def test_axes_can_have_other_names_and_no_ticks() -> None:
    c = Canvas(200, 200)
    plane = VectorPlane(100, 100, 20, 3)
    plane.axes(c, names=AxisNames("c₁", "c₂"))
    labels = texts(c)
    assert "c₁" in labels and "c₂" in labels and "x" not in labels and labels.count("2") == 2
    c = Canvas(200, 200)
    plane.axes(c, tick_step=None, names=AxisNames("u", "w"))
    assert sorted(texts(c)) == ["u", "w"]


def test_grid_image_stays_inside_the_plane() -> None:
    c = Canvas(200, 200)
    plane = VectorPlane(100, 100, 20, 3)
    plane.grid_image(c, ((5.0, 2.0), (1.0, 4.0)))
    for line in elements(c, "polyline"):
        for x, y in points(line):
            assert 40 - 1e-6 <= x <= 160 + 1e-6 and 40 - 1e-6 <= y <= 160 + 1e-6


def test_identity_grid_has_two_lines_per_integer() -> None:
    c = Canvas(200, 200)
    VectorPlane(100, 100, 20, 2).grid_image(c, IDENTITY)
    assert len(elements(c, "polyline")) == 10


def test_square_image_is_the_parallelogram_of_the_columns() -> None:
    c = Canvas(200, 200)
    VectorPlane(100, 100, 10, 4).square_image(c, ((2.0, 1.0), (0.0, 1.0)))
    corners = points(elements(c, "polygon")[0])
    flat = [v for corner in corners for v in corner]
    assert flat == pytest.approx([100, 100, 120, 100, 130, 90, 110, 90])


def test_vector_draws_an_arrow_and_its_label() -> None:
    c = Canvas(200, 200)
    VectorPlane(100, 100, 10, 4).vector(c, (2.0, 1.0), label="v")
    assert texts(c) == ["v"] and len(elements(c, "polygon")) == 1


def test_circle_image_of_a_scaling_is_an_ellipse() -> None:
    c = Canvas(200, 200)
    VectorPlane(100, 100, 10, 4).circle_image(c, ((3.0, 0.0), (0.0, 1.0)))
    xs = [x for x, _ in points(elements(c, "polyline")[0])]
    assert max(xs) == pytest.approx(130) and min(xs) == pytest.approx(70)
