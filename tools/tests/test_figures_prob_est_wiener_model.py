import pytest
from figures.prob_est_wiener_model import (
    COUPLE_SIGMA,
    NOISE_VAR,
    best_weight,
    combined_rms,
    kalman,
    record,
    smoother,
    spectrum,
    steady_gain,
    wiener_gain,
)

LENGTH = 4096


def _mse(estimate: list[float], signal: list[float]) -> float:
    return sum((e - x) ** 2 for e, x in zip(estimate, signal, strict=True)) / len(signal)


def test_best_weight_beats_the_better_sensor() -> None:
    w = best_weight()
    assert w == pytest.approx(0.1379, abs=1e-4)
    assert combined_rms(w) < COUPLE_SIGMA
    assert combined_rms(w) == pytest.approx(0.1857, abs=1e-4)
    assert combined_rms(0.0) == pytest.approx(COUPLE_SIGMA)


def test_spectrum_and_wiener_gain_at_the_ends() -> None:
    assert spectrum(0.0) == pytest.approx(19.0)
    assert spectrum(0.5) == pytest.approx(0.0526, abs=1e-4)
    assert wiener_gain(0.0) == pytest.approx(0.95)
    assert wiener_gain(0.5) == pytest.approx(0.05, abs=1e-3)


def test_steady_kalman_gain_equals_its_error_variance() -> None:
    gain, p = steady_gain()
    assert gain == pytest.approx(0.3036, abs=1e-4)
    assert p == pytest.approx(gain * NOISE_VAR)


def test_filters_reproduce_the_chapter_errors() -> None:
    signal, measured = record(LENGTH)
    assert round(_mse(measured, signal), 3) == pytest.approx(0.992)
    assert round(_mse(kalman(measured), signal), 3) == pytest.approx(0.297)
    assert round(_mse(smoother(measured), signal), 3) == pytest.approx(0.207)
