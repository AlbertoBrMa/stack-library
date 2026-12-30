import pytest
from figures.prob_est_kalman_model import rms as rms_after
from figures.prob_est_pendulum_model import ekf, simulate

SAMPLES = 1000


def rms(estimated: list[float], truth: list[float]) -> float:
    return rms_after(estimated, truth, skip=0)


def test_small_swings_make_both_filters_equal() -> None:
    angles, measured = simulate(SAMPLES, 0.2)
    assert rms(ekf(measured), angles) == pytest.approx(rms(ekf(measured, linear=True), angles),
                                                      abs=1e-3)


def test_large_swings_need_the_extended_filter() -> None:
    angles, measured = simulate(SAMPLES, 1.2)
    assert round(rms(ekf(measured), angles), 3) == pytest.approx(0.034)
    assert round(rms(ekf(measured, linear=True), angles), 3) == pytest.approx(0.136)
