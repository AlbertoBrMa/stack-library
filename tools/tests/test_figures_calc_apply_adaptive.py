import itertools
import math

import pytest
from figures.calc_apply_adaptive import (
    GAUSS_WEIGHTS,
    KRONROD_NODES,
    KRONROD_WEIGHTS,
    gauss_kronrod,
    kronrod_partition,
    simpson_partition,
)

LEGENDRE_DEGREE = 7


def legendre(n: int, x: float) -> float:
    previous, current = 1.0, x
    for k in range(1, n):
        previous, current = current, ((2 * k + 1) * x * current - k * previous) / (k + 1)
    return current


def test_both_rules_have_weights_that_add_up_to_the_length_of_the_interval() -> None:
    assert 2 * sum(KRONROD_WEIGHTS) - KRONROD_WEIGHTS[-1] == pytest.approx(2, abs=1e-15)
    assert 2 * sum(GAUSS_WEIGHTS) - GAUSS_WEIGHTS[-1] == pytest.approx(2, abs=1e-15)


def test_gauss_nodes_are_the_roots_of_the_legendre_polynomial() -> None:
    for node in (*KRONROD_NODES[1::2], 0.0):
        assert abs(legendre(LEGENDRE_DEGREE, node)) < 1e-14


@pytest.mark.parametrize("degree", [0, 5, 13, 22])
def test_kronrod_is_exact_up_to_degree_22(degree: int) -> None:
    value, _ = gauss_kronrod(lambda x: x**degree, 0.0, 1.0)
    assert value == pytest.approx(1 / (degree + 1), rel=1e-14)


def test_the_error_estimate_vanishes_only_while_gauss_is_exact() -> None:
    assert gauss_kronrod(lambda x: x**13, 0.0, 1.0)[1] < 1e-15
    assert gauss_kronrod(lambda x: x**14, 0.0, 1.0)[1] > 1e-10


def contiguous(spans: list[tuple[float, float]], a: float, b: float) -> bool:
    joints = all(left[1] == right[0] for left, right in itertools.pairwise(spans))
    return spans[0][0] == a and spans[-1][1] == b and joints


def test_simpson_partition_matches_the_numbers_of_the_chapter() -> None:
    p = simpson_partition(math.sqrt, 0.0, 1.0, 1e-10)
    assert p.evaluations == 985 and contiguous(p.spans, 0.0, 1.0)
    assert p.value == pytest.approx(2 / 3, abs=1e-13)
    assert p.evaluations == 3 + 2 * (2 * len(p.spans) - 1)


def test_kronrod_partition_matches_the_numbers_of_the_chapter() -> None:
    p = kronrod_partition(math.sqrt, 0.0, 1.0, 1e-10)
    assert p.evaluations == 465 and contiguous(p.spans, 0.0, 1.0)
    assert p.value == pytest.approx(2 / 3, abs=1e-11)
    assert p.evaluations == 15 * (2 * len(p.spans) - 1)
