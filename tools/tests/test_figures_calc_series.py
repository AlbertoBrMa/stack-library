import math

import pytest
from figures.calc_series import (
    DegreeError,
    exp_taylor,
    lagrange_bound,
    ln1p_taylor,
    partial_sums,
    sin_taylor,
)


def test_partial_sums_accumulate_in_order() -> None:
    assert partial_sums([1.0, 0.5, 0.25]) == [1.0, 1.5, 1.75]
    assert partial_sums([]) == []


def test_exp_taylor_matches_the_chapter_errors() -> None:
    assert exp_taylor(0.3, 0) == 1.0
    assert exp_taylor(1.0, 2) == 2.5
    assert abs(exp_taylor(1.0, 17) - math.e) <= math.ulp(math.e)


def test_sin_taylor_keeps_only_odd_powers() -> None:
    assert sin_taylor(0.5, 1) == sin_taylor(0.5, 2) == 0.5
    assert sin_taylor(2.0, 3) == pytest.approx(2.0 - 8 / 6)
    assert abs(sin_taylor(0.5, 15) - math.sin(0.5)) < 1e-16


def test_ln1p_taylor_converges_inside_the_radius_only() -> None:
    assert ln1p_taylor(0.5, 40) == pytest.approx(math.log1p(0.5), abs=1e-12)
    assert abs(ln1p_taylor(1.5, 40)) > 1e4


def test_lagrange_bound_is_the_next_term_with_the_derivative_bound() -> None:
    assert lagrange_bound(3.0, 1.0, 2) == pytest.approx(0.5)
    assert lagrange_bound(1.0, -2.0, 1) == pytest.approx(2.0)


def test_negative_degree_is_rejected() -> None:
    with pytest.raises(DegreeError):
        exp_taylor(1.0, -1)
