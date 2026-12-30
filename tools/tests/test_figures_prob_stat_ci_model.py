import statistics

import pytest
from figures.prob_stat_ci_model import (
    Z95,
    bootstrap_medians,
    coverage,
    coverage_intervals,
    percentile_interval,
    t_cdf,
    t_pdf,
    t_quantile,
    t_statistics,
    wald,
    wilson,
)
from figures.prob_stat_model import REF_MU


def test_four_of_the_hundred_intervals_miss() -> None:
    misses = sum(not lo <= REF_MU <= hi for lo, hi in coverage_intervals())
    assert misses == 4


@pytest.mark.parametrize(("nu", "expected"), [(1, 12.706), (2, 4.303), (4, 2.776), (30, 2.042)])
def test_t_quantiles_match_the_tables(nu: int, expected: float) -> None:
    assert t_quantile(0.975, nu) == pytest.approx(expected, abs=2e-3)


def test_t_cdf_is_symmetric_and_pdf_tends_to_normal() -> None:
    assert t_cdf(0.0, 5) == pytest.approx(0.5, abs=1e-9)
    assert t_cdf(1.5, 5) + t_cdf(-1.5, 5) == pytest.approx(1.0, abs=1e-9)
    assert t_pdf(0.0, 1000) == pytest.approx(0.39894, abs=1e-3)


def test_t_statistics_cover_with_the_student_quantile() -> None:
    ts = t_statistics()
    critical = t_quantile(0.975, 4)
    inside = sum(abs(t) < critical for t in ts) / len(ts)
    assert inside == pytest.approx(0.95, abs=0.01)
    assert sum(abs(t) < Z95 for t in ts) / len(ts) < 0.9


def test_wald_degenerates_and_wilson_does_not() -> None:
    assert wald(0, 50) == (0.0, 0.0)
    lo, hi = wilson(0, 50)
    assert lo == pytest.approx(0.0, abs=1e-12)
    assert hi > 0.05
    assert coverage(wald, 50, 0.02) == pytest.approx(0.635, abs=1e-3)
    assert coverage(wilson, 50, 0.02) > 0.9


def test_bootstrap_median_interval_contains_the_median() -> None:
    median, resampled = bootstrap_medians()
    lo, hi = percentile_interval(resampled)
    assert resampled == sorted(resampled)
    assert lo < median < hi
    assert median == pytest.approx(25.7, abs=0.05)
    assert statistics.median(resampled) == pytest.approx(median, rel=0.1)
