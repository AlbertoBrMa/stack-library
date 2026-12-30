import pytest
from figures.prob_stat_test_model import (
    ALPHA,
    LOOKS,
    idea_p_values,
    lot_and_null,
    peeking_rates,
    power_approx,
    power_simulated,
)


def test_lot_statistic_and_null_tail_match_the_chapter() -> None:
    observed, null = lot_and_null()
    assert observed == pytest.approx(2.582, abs=1e-3)
    tail = sum(abs(t) >= observed for t in null) / len(null)
    assert tail == pytest.approx(0.0179, abs=1e-3)


def test_null_p_values_are_uniform_and_real_ones_are_small() -> None:
    null, real = idea_p_values()
    assert sum(p < ALPHA for p in null) / len(null) == pytest.approx(ALPHA, abs=0.01)
    assert sum(p < ALPHA for p in real) / len(real) > 0.4


def test_power_grows_with_n_and_the_approximation_follows_the_simulation() -> None:
    assert power_approx(0.0, 20) == pytest.approx(ALPHA, abs=1e-9)
    assert power_approx(0.75, 10) < power_approx(0.75, 20) < power_approx(0.75, 40)
    assert power_simulated(0.75, 20, 2000, 1) == pytest.approx(power_approx(0.75, 20), abs=0.05)


def test_peeking_inflates_the_false_positive_rate() -> None:
    rates = peeking_rates()
    assert len(rates) == LOOKS
    assert rates == sorted(rates)
    assert rates[0] == pytest.approx(ALPHA, abs=0.01)
    assert rates[-1] == pytest.approx(0.2555, abs=1e-3)
