import pytest
from figures.calc_series_complex import ComplexPlane, PlaneSizeError
from figures.svg import Canvas
from grid_svg import elements, number, points, texts


def test_px_puts_the_imaginary_axis_upwards() -> None:
    plane = ComplexPlane(100, 100, 10, 3)
    assert plane.px(0j) == pytest.approx((100, 100))
    assert plane.px(2 + 1j) == pytest.approx((120, 90))


def test_extent_must_be_positive() -> None:
    with pytest.raises(PlaneSizeError):
        ComplexPlane(0, 0, 10, 0)


def test_axes_label_re_im_and_ticks_without_the_origin() -> None:
    c = Canvas(200, 200)
    ComplexPlane(100, 100, 20, 2).axes(c, tick_step=1.0)
    labels = texts(c)
    assert "Re" in labels and "Im" in labels
    assert labels.count("1") == 2 and labels.count("\N{MINUS SIGN}2") == 2 and "0" not in labels


def test_axes_with_short_negative_side_skip_far_ticks() -> None:
    c = Canvas(200, 200)
    ComplexPlane(50, 150, 20, 3).axes(c, tick_step=1.0, negative=0.5)
    assert not any(t.startswith("\N{MINUS SIGN}") for t in texts(c))


def test_circle_has_the_requested_radius() -> None:
    c = Canvas(200, 200)
    ComplexPlane(100, 100, 40, 2).circle(c, 1.5)
    xs = [x for x, _ in points(elements(c, "polyline")[0])]
    assert max(xs) == pytest.approx(160) and min(xs) == pytest.approx(40)


def test_dot_and_vector_land_on_the_point() -> None:
    c = Canvas(200, 200)
    plane = ComplexPlane(100, 100, 10, 5)
    plane.dot(c, 3 - 2j)
    plane.vector(c, 3 - 2j)
    circle = elements(c, "circle")[0]
    assert (number(circle, "cx"), number(circle, "cy")) == (130, 120)
    assert circle.get("stroke") == circle.get("fill")
    assert points(elements(c, "polygon")[0])[0] == (130, 120)
