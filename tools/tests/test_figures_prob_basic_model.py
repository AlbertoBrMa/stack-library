import pytest
from figures.prob_basic_model import binomial, cumulative, geometric, hypergeometric, poisson


def test_binomial_matches_chapter_4() -> None:
    assert binomial(50, 0.02, 0) == pytest.approx(0.98**50)
    assert binomial(50, 0.02, 1) == pytest.approx(0.3716, abs=1e-4)
    assert binomial(5, 0.5, 6) == 0.0


def test_poisson_sums_to_one_and_matches_chapter_4() -> None:
    assert sum(poisson(8, k) for k in range(60)) == pytest.approx(1.0)
    assert poisson(8, 8) == pytest.approx(0.1396, abs=1e-4)
    assert poisson(3, -1) == 0.0


def test_hypergeometric_sampling_plan_of_chapter_4() -> None:
    assert hypergeometric(200, 20, 27, 0) == pytest.approx(0.0469, abs=1e-4)
    assert sum(hypergeometric(200, 4, 20, k) for k in range(5)) == pytest.approx(1.0)


def test_geometric_and_cumulative() -> None:
    assert geometric(0.7, 0) == 0.0
    assert cumulative(lambda k: geometric(0.7, k), 3) == pytest.approx(0.973)
