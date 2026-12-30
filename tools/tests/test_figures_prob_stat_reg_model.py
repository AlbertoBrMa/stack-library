import math
import statistics

import pytest
from figures.la_space_model import A_IEC, B_IEC
from figures.prob_stat_reg_model import (
    REWORK_LIMIT,
    band_halfwidth,
    coefficient_covariance,
    ellipse_points,
    fit,
    inside_fraction,
    offsets,
    reference_fit,
    reference_residuals,
    regression_slope,
    repeated_coefficients,
)


def test_reference_fit_reproduces_linear_algebra_13() -> None:
    c0, c1, c2 = reference_fit().coef
    assert c0 == pytest.approx(100.0093, abs=1e-4)
    assert c1 / c0 == pytest.approx(3.901774e-3, rel=1e-6)
    assert c2 / c0 == pytest.approx(-5.4469e-7, rel=1e-4)
    assert reference_fit().s == pytest.approx(0.0544, abs=1e-4)


def test_fit_is_exact_on_a_noiseless_parabola() -> None:
    ts = [0.0, 1.0, 2.0, 3.0]
    exact = fit(ts, [1 + 2 * t - 0.5 * t * t for t in ts])
    assert exact.coef == pytest.approx([1.0, 2.0, -0.5], abs=1e-9)
    assert exact.s == pytest.approx(0.0, abs=1e-6)


def test_delta_method_covariance_matches_the_simulated_calibrations() -> None:
    cov = coefficient_covariance()
    cloud = repeated_coefficients()
    a, b = zip(*cloud, strict=True)
    assert statistics.stdev(a) == pytest.approx(math.sqrt(cov[0][0]), rel=0.03)
    assert statistics.stdev(b) == pytest.approx(math.sqrt(cov[1][1]), rel=0.03)
    assert cov[0][1] / math.sqrt(cov[0][0] * cov[1][1]) == pytest.approx(-0.948, abs=1e-3)
    assert inside_fraction(cloud, cov, (A_IEC, B_IEC), 1.0) == pytest.approx(0.393, abs=0.02)
    assert inside_fraction(cloud, cov, (A_IEC, B_IEC), 2.0) == pytest.approx(0.865, abs=0.02)


def test_ellipse_points_sit_at_the_requested_mahalanobis_distance() -> None:
    cov = [[4.0, 1.0], [1.0, 2.0]]
    ring = ellipse_points(cov, (1.0, -1.0), 2.0, steps=12)
    assert ring[0] == pytest.approx(ring[-1])
    assert inside_fraction(ring, cov, (1.0, -1.0), 2.0 + 1e-6) == 1.0
    assert inside_fraction(ring, cov, (1.0, -1.0), 2.0 - 1e-6) == 0.0


def test_bands_match_the_chapter_table() -> None:
    fitted, q = reference_fit(), 2.101
    assert band_halfwidth(fitted, 100.0, q, prediction=False) == pytest.approx(0.0375, abs=2e-4)
    assert band_halfwidth(fitted, 250.0, q, prediction=True) == pytest.approx(0.1952, abs=2e-4)
    residuals = reference_residuals()
    assert len(residuals) == 21
    assert abs(sum(r for _, r in residuals)) < 1e-6


def test_extreme_chips_regress_towards_the_mean() -> None:
    first, second = offsets()
    picked = [(f, s) for f, s in zip(first, second, strict=True) if abs(f) > REWORK_LIMIT]
    assert len(picked) == 776
    second_mean = statistics.fmean(abs(s) for _, s in picked)
    shrink = second_mean / statistics.fmean(abs(f) for f, _ in picked)
    assert shrink == pytest.approx(regression_slope(), abs=0.05)
    assert regression_slope() == pytest.approx(0.8)
