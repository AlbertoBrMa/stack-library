import pytest
from figures.prob_est_queue_model import (
    LAMBDA,
    LOAD_RUNS,
    LOADS,
    MEAN_SERVICE,
    MU,
    arrivals,
    load_runs,
    mean_sojourn,
    mm1,
    sojourn_theory,
)
from figures.prob_plot import rng


def test_reference_server_is_at_eighty_percent() -> None:
    assert pytest.approx(0.8) == LAMBDA / MU
    assert sojourn_theory(0.8) == pytest.approx(0.050)


def test_arrivals_are_sorted_and_inside_the_window() -> None:
    times = arrivals(LAMBDA, 1.0, rng(1))
    assert times == sorted(times)
    assert times[0] > 0 and times[-1] <= 1.0
    assert 50 < len(times) < 110


def test_mm1_departures_follow_lindley() -> None:
    arrived, departed = mm1(LAMBDA, MU, 1000, rng(2))
    assert all(d > a for a, d in zip(arrived, departed, strict=True))
    assert departed == sorted(departed)


def test_mm1_mean_matches_theory_roughly() -> None:
    arrived, departed = mm1(0.5 * MU, MU, 20_000, rng(3))
    assert mean_sojourn(arrived, departed) == pytest.approx(sojourn_theory(0.5), rel=0.1)


def test_load_runs_match_the_chapter() -> None:
    runs = load_runs()
    assert [rho for rho, _ in runs] == list(LOADS)
    assert all(len(means) == LOAD_RUNS for _, means in runs)
    assert round(runs[0][1][0] * 1000, 1) == 19.7
    assert round(runs[-1][1][-1] * 1000, 1) == 220.4


def test_arrivals_add_exponential_gaps_like_the_chapter() -> None:
    gen, t, expected = rng(3), 0.0, []
    while (t := t + gen.expovariate(LAMBDA)) <= 0.1:
        expected.append(t)
    assert arrivals(LAMBDA, 0.1, rng(3)) == pytest.approx(expected, rel=1e-8)


def test_mean_service_is_ten_milliseconds() -> None:
    assert pytest.approx(0.010) == MEAN_SERVICE
