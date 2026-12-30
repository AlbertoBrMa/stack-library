import math
from fractions import Fraction

import pytest
from figures.prob_limit_clt import (
    bernoulli_distance,
    exponential_distance,
    gamma_cdf,
    irwin_hall_cdf,
    uniform_distance,
)


def test_gamma_cdf_matches_the_exponential_and_erlang() -> None:
    assert gamma_cdf(1.0, 1) == pytest.approx(1 - math.exp(-1))
    assert gamma_cdf(2.0, 2) == pytest.approx(1 - 3 * math.exp(-2))
    assert gamma_cdf(0.0, 3) == 0.0


def test_irwin_hall_cdf_is_exact() -> None:
    assert irwin_hall_cdf(Fraction(1, 2), 1) == Fraction(1, 2)
    assert irwin_hall_cdf(Fraction(1), 2) == Fraction(1, 2)
    assert irwin_hall_cdf(Fraction(3, 2), 3) == Fraction(1, 2)
    assert irwin_hall_cdf(Fraction(1, 2), 2) == Fraction(1, 8)
    assert irwin_hall_cdf(Fraction(-1), 4) == 0
    assert irwin_hall_cdf(Fraction(5), 4) == 1


def test_exponential_distance_matches_the_chapter() -> None:
    got = [round(exponential_distance(n), 3) for n in (1, 2, 10, 30, 100)]
    assert got == pytest.approx([0.159, 0.094, 0.042, 0.024, 0.013], abs=1e-3)


def test_distances_shrink_with_n() -> None:
    uniform = [uniform_distance(n) for n in (1, 2, 4, 10)]
    assert uniform == sorted(uniform, reverse=True)
    assert uniform[-1] < 0.01
    assert bernoulli_distance(100) < bernoulli_distance(10) < bernoulli_distance(1)
    assert bernoulli_distance(100) == pytest.approx(0.04, abs=0.01)
