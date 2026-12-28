import math

import pytest
from figures.geometry import direction, polar, rotated


def test_direction_is_a_unit_vector_with_y_down() -> None:
    assert direction(90) == pytest.approx((0, -1))
    assert math.hypot(*direction(37)) == pytest.approx(1)


def test_polar_uses_mathematical_angles() -> None:
    assert polar((100, 100), 10, 0) == pytest.approx((110, 100))
    assert polar((100, 100), 10, 90) == pytest.approx((100, 90))
    assert polar((100, 100), 10, 180) == pytest.approx((90, 100))


def test_polar_with_zero_length_is_exactly_the_centre() -> None:
    assert polar((12.5, 7.25), 0, 210) == (12.5, 7.25)


def test_rotated_moves_along_the_direction_and_across_to_its_right() -> None:
    assert rotated((0, 0), 0, 10, 3) == pytest.approx((10, 3))
    assert rotated((0, 0), 90, 10, 3) == pytest.approx((3, -10))
    assert rotated((5, 5), 30, 8, 0) == polar((5, 5), 8, 30)
