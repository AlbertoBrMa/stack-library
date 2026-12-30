import statistics

import pytest
from figures.prob_stat_model import (
    EXPERIMENTS,
    READINGS,
    SERIAL_TOTAL,
    exp_relative_loglik,
    scaled_chi2_pdf,
    serial_estimates,
    variance_estimates,
)


def test_variance_estimates_are_unbiased_with_n_minus_one() -> None:
    ratios = variance_estimates()
    assert len(ratios) == EXPERIMENTS
    assert statistics.fmean(ratios) == pytest.approx(1.0, abs=0.02)
    assert statistics.variance(ratios) == pytest.approx(2 / (READINGS - 1), rel=0.05)


def test_scaled_chi2_integrates_one_and_has_mean_one() -> None:
    step = 0.001
    ys = [step * (k + 0.5) for k in range(int(8 / step))]
    area = sum(scaled_chi2_pdf(y, 4) for y in ys) * step
    mean = sum(y * scaled_chi2_pdf(y, 4) for y in ys) * step
    assert area == pytest.approx(1.0, abs=1e-3)
    assert mean == pytest.approx(1.0, abs=1e-3)
    assert scaled_chi2_pdf(-1.0, 4) == 0.0


def test_exponential_loglik_peaks_at_the_estimate() -> None:
    assert exp_relative_loglik(20, 1.0) == 0.0
    assert exp_relative_loglik(20, 0.8) < 0.0
    assert exp_relative_loglik(20, 1.2) < 0.0
    assert exp_relative_loglik(200, 1.2) < exp_relative_loglik(20, 1.2)


def test_serial_estimators_match_the_chapter_biases() -> None:
    estimates = serial_estimates()
    biases = {k: statistics.fmean(v) - SERIAL_TOTAL for k, v in estimates.items()}
    assert abs(biases["momentos"]) < 10
    assert biases["máximo"] == pytest.approx(-91, abs=5)
    assert abs(biases["corregido"]) < 5
    assert statistics.stdev(estimates["corregido"]) < statistics.stdev(estimates["momentos"])
