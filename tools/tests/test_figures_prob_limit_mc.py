import math
import random

import pytest
from figures.prob_limit_mc import (
    DESIGN_POINT,
    FAILURE_LIMIT,
    GAUSS5_EXACT,
    antithetic_stderr,
    failure_boundary,
    gauss5,
    halton_error,
    halton_point,
    plain_stderr,
    radical_inverse,
    standard_error,
)
from figures.prob_limit_model import R_NOMINAL, V_NOMINAL, divider


def test_radical_inverse_mirrors_the_digits() -> None:
    assert [radical_inverse(k, 2) for k in range(1, 6)] == [0.5, 0.25, 0.75, 0.125, 0.625]
    assert radical_inverse(7, 3) == pytest.approx(5 / 9)  # 7 = 21 en base 3 -> 0,12


def test_halton_point_uses_one_prime_per_coordinate() -> None:
    assert halton_point(1) == pytest.approx([1 / 2, 1 / 3, 1 / 5, 1 / 7, 1 / 11])
    assert len(halton_point(3, 2)) == 2


def test_gauss5_exact_value_is_the_fifth_power() -> None:
    one = math.sqrt(math.pi) / 2 * math.erf(1)
    assert pytest.approx(one**5) == GAUSS5_EXACT
    assert gauss5([0.0] * 5) == 1.0


def test_standard_error_of_known_values() -> None:
    assert standard_error([1.0, 2.0, 3.0, 4.0]) == pytest.approx(math.sqrt(5 / 3 / 4))


def test_variance_reduction_orders_the_errors() -> None:
    n = 4000
    plain = plain_stderr(n, random.Random(2026))  # noqa: S311
    anti = antithetic_stderr(n, random.Random(2026))  # noqa: S311
    assert anti < plain / 1.5
    assert halton_error(n) < plain


@pytest.mark.parametrize("upper", [True, False])
def test_failure_boundary_is_on_the_limit(upper: bool) -> None:
    e1 = 0.004
    e2 = failure_boundary(e1, upper)
    v = divider(R_NOMINAL * (1 + e1), R_NOMINAL * (1 + e2))
    sign = 1 if upper else -1
    assert v - V_NOMINAL == pytest.approx(sign * FAILURE_LIMIT)


def test_design_point_is_close_to_the_upper_boundary() -> None:
    e1, e2 = DESIGN_POINT
    assert failure_boundary(e1, upper=True) == pytest.approx(e2, abs=1e-3)
