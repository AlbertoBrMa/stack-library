import math
import random
import statistics

import pytest
from figures.prob_limit_model import (
    NORMAL_SIGMA,
    SENSOR_RHO,
    SENSOR_SIGMAS,
    SERVICES,
    UNIFORM_SIGMA,
    V_NOMINAL,
    cabinet,
    chain_totals,
    divider,
    divider_errors,
    sensor_cholesky,
    sensor_noise,
)


def test_cholesky_factor_reproduces_the_covariance() -> None:
    (a, b), (c, d) = sensor_cholesky()
    s1, s2 = SENSOR_SIGMAS
    assert b == 0.0
    assert a * a == pytest.approx(s1**2)
    assert a * c == pytest.approx(SENSOR_RHO * s1 * s2)
    assert c * c + d * d == pytest.approx(s2**2)


def test_sensor_noise_has_the_chapter_correlation() -> None:
    azar = random.Random(2026)  # noqa: S311
    pairs = [sensor_noise(azar) for _ in range(20_000)]
    e1, e2 = zip(*pairs, strict=True)
    assert statistics.correlation(e1, e2) == pytest.approx(SENSOR_RHO, abs=0.02)
    assert statistics.stdev(e2) == pytest.approx(SENSOR_SIGMAS[1], rel=0.03)


def test_divider_is_half_with_equal_resistors() -> None:
    assert divider(10e3, 10e3) == pytest.approx(V_NOMINAL)
    assert divider(1.0, 3.0) == pytest.approx(3.75)


@pytest.mark.parametrize(("kind", "sigma"), [("uniforme", UNIFORM_SIGMA), ("normal", NORMAL_SIGMA)])
def test_divider_errors_follow_the_linear_propagation(kind: str, sigma: float) -> None:
    errors = divider_errors(kind, 20_000, 2026)
    assert abs(statistics.fmean(errors)) < 1e-3
    expected = 5.0 / 4 * math.sqrt(2) * sigma
    assert statistics.stdev(errors) == pytest.approx(expected, rel=0.03)
    assert divider_errors(kind, 10, 1) == divider_errors(kind, 10, 1)


def test_chain_totals_median_is_above_the_sum_of_medians() -> None:
    totals = chain_totals(20_000, 2026)
    assert min(totals) > 0
    assert statistics.median(totals) > sum(m for m, _ in SERVICES)
    p99 = sorted(totals)[int(0.99 * len(totals))]
    assert p99 == pytest.approx(138, rel=0.05)


def test_cabinet_is_confounded_by_the_ambient() -> None:
    azar = random.Random(2026)  # noqa: S311
    rows = [cabinet(azar) for _ in range(5000)]
    assert all(15 <= r.ambient <= 40 for r in rows)
    rpm = [r.rpm for r in rows]
    component = [r.component for r in rows]
    assert statistics.correlation(rpm, component) > 0.2
    hot = [r for r in rows if r.ambient > 35]
    within = statistics.correlation([r.rpm for r in hot], [r.component for r in hot])
    assert within < 0
