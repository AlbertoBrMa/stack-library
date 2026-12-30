import math

import pytest
from figures.prob_est_kalman_model import (
    BEST_Q,
    GAIN,
    Q_ENC,
    TAU,
    diagnostics,
    differences,
    discretize,
    estimate,
    measure,
    profile,
    rms,
    signals_observer,
    simulate_motor,
)

Bench = tuple[list[float], list[float], list[float], list[float]]


@pytest.fixture(scope="module")
def bench() -> Bench:
    volts, loads = profile()
    motor = simulate_motor(volts, loads)
    return (volts, [measure(s.theta) for s in motor], [s.omega for s in motor],
            [s.current for s in motor])


def test_discretization_settles_at_the_static_gain() -> None:
    a, b = discretize()
    assert a[1][1] == pytest.approx(math.exp(-1e-3 / TAU))
    assert [a[0][2], a[1][2]] == b[:2]
    assert b[1] / (1 - a[1][1]) == pytest.approx(GAIN)


def test_measure_returns_the_centre_of_the_count() -> None:
    assert measure(0.0) == pytest.approx(Q_ENC / 2)
    assert measure(-1e-9) == pytest.approx(-Q_ENC / 2)
    assert differences([Q_ENC / 2, 1.5 * Q_ENC]) == pytest.approx([0.0, Q_ENC / 1e-3])


def test_kalman_beats_differences_and_the_slow_observer(bench: Bench) -> None:
    volts, measured, speed, currents = bench
    kalman = rms([s[1] for s in estimate(measured, volts, BEST_Q).states], speed)
    assert round(rms(differences(measured), speed), 2) == pytest.approx(1.32)
    assert round(rms(signals_observer(measured, currents, 0.9), speed), 2) == pytest.approx(1.27)
    assert round(kalman, 2) == pytest.approx(0.25)


def test_innovation_is_white_at_the_best_tuning(bench: Bench) -> None:
    volts, measured, _, _ = bench
    nis, lag = diagnostics(estimate(measured, volts, BEST_Q))
    assert nis == pytest.approx(1.07, abs=0.01)
    assert abs(lag) < 0.02
    nis_low, lag_low = diagnostics(estimate(measured, volts, BEST_Q / 100))
    assert nis_low > 5 and lag_low > 0.8
