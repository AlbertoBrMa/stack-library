import math

import pytest
from figures.em_radiation import PolarFrame, normalized
from figures.svg import Canvas

FRAME = PolarFrame(100, 100, 50)


def test_axis_points_up_and_broadside_points_right() -> None:
    assert FRAME.px(0.0, 1.0) == pytest.approx((100, 50))
    assert FRAME.px(math.pi / 2, 1.0) == pytest.approx((150, 100))
    assert FRAME.px(math.pi / 2, 1.0, mirror=True) == pytest.approx((50, 100))


def test_normalized_scales_the_maximum_to_one() -> None:
    assert normalized([1.0, 4.0, 2.0]) == [0.25, 1.0, 0.5]


def test_curve_draws_both_halves() -> None:
    c = Canvas(200, 200)
    FRAME.curve(c, math.sin)
    assert sum(part.startswith("<polyline") for part in c.parts) == 2
