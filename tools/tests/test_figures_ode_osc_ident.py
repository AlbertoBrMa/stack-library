import math

import pytest
from figures.ode_osc_ident import (
    PERIOD_COUNTS,
    SAMPLE_DT,
    green_varying,
    identified,
    identify,
    mls,
    pulse_response,
)

SAMPLES = 200


def test_green_function_depends_on_when_the_kick_happens() -> None:
    assert green_varying(1.0, 2.0) == 0.0
    assert green_varying(2.0, 2.0) == pytest.approx(1.0)
    assert [round(green_varying(t + 1, t), 2) for t in (0.0, 2.0, 4.0)] == [0.29, 0.28, 0.59]


def test_mls_is_balanced_and_white() -> None:
    x = mls()
    p = len(x)
    assert p == 1023
    assert sum(x) == 1.0
    for k in (1, 5, 300):
        assert sum(x[n] * x[(n - k) % p] for n in range(p)) == -1.0


def test_identify_is_exact_without_noise() -> None:
    x = mls()
    h = [1.0, 0.5, -0.25]
    y = [sum(h[j] * x[(n - j) % len(x)] for j in range(len(h))) for n in range(len(x))]
    est = identify(x, y)
    assert [v * SAMPLE_DT for v in est[:4]] == pytest.approx([1.0, 0.5, -0.25, 0.0], abs=1e-12)


def test_noise_falls_with_periods_as_in_chapter_nine() -> None:
    truth = [pulse_response(k) for k in range(SAMPLES)]
    peak = max(truth)
    errors = []
    runs = identified()
    for m in PERIOD_COUNTS:
        est = runs[m]
        squares = sum((e - v) ** 2 for e, v in zip(est[:SAMPLES], truth, strict=True))
        rms = math.sqrt(squares / SAMPLES)
        errors.append(round(100 * rms / peak, 2))
    assert errors == [3.44, 0.97, 0.51]
