import pytest
from figures.prob_est_sim import (
    Arrival,
    Service,
    batch_means,
    exponential,
    poisson,
    simulate,
    varying_poisson,
)


def listed(times: list[float]) -> Arrival:
    pending = iter(times)
    return lambda rng, t: next(pending)


def durations(values: list[float]) -> Service:
    pending = iter(values)
    return lambda rng: next(pending)


ARRIVALS = [0.5, 1.0, 1.25, 4.0]
SERVICES = [1.0, 0.5, 0.25, 0.5]


def test_single_server_trace_by_hand() -> None:
    run = simulate(listed(ARRIVALS), durations(SERVICES), customers=4)
    assert run.started == [0.5, 1.5, 2.0, 4.0]
    assert run.departed == [1.5, 2.0, 2.25, 4.5]
    assert run.server == [0, 0, 0, 0]


def test_two_servers_break_ties_by_creation_order() -> None:
    run = simulate(listed(ARRIVALS), durations(SERVICES), servers=2, customers=4)
    assert run.started == [0.5, 1.0, 1.5, 4.0]
    assert run.server == [0, 1, 0, 0]


def test_capacity_rejects_what_does_not_fit() -> None:
    run = simulate(listed(ARRIVALS), durations(SERVICES), capacity=1, customers=4)
    assert run.rejected == 2
    assert run.arrived == [0.5, 4.0]


def test_reference_queue_matches_the_chapter() -> None:
    sojourn = simulate(poisson(80.0), exponential(0.010)).sojourn()
    assert sum(sojourn) / len(sojourn) == pytest.approx(0.0500881, abs=1e-6)


def test_peak_with_limit_rejects_like_the_chapter() -> None:
    def rate(t: float) -> float:
        return 240.0 if 20 <= t < 25 else 160.0

    run = simulate(varying_poisson(rate, 240.0), exponential(0.010), servers=2, customers=7000,
                   capacity=50)
    assert run.rejected == 171


def test_batch_means_discards_and_splits() -> None:
    values = [0.0] * 10 + [1.0] * 10 + [3.0] * 10
    assert batch_means(values, batches=2, discard=1 / 3) == [1.0, 3.0]
