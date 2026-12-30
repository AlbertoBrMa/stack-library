"""Tests de `figures.ode_num_chaos`: Lorenz, el mapa logístico y el péndulo forzado."""

import math

import pytest
from figures.ode_model_ref import LORENZ_START
from figures.ode_num_chaos import (
    LORENZ_LYAPUNOV,
    benettin,
    logistic_tail,
    lorenz_run,
    poincare,
    poly_sin,
    separations,
    wrap,
)


def test_poly_sin_matches_math_sin() -> None:
    worst = max(abs(poly_sin(k / 37) - math.sin(k / 37)) for k in range(-2000, 2000))
    assert worst < 1e-14


def test_lorenz_two_starts_separate() -> None:
    a = lorenz_run(LORENZ_START, steps=4000)
    b = lorenz_run((LORENZ_START[0] + 1e-9, *LORENZ_START[1:]), steps=4000)
    gaps = separations(a, b)
    assert gaps[1000] < 1e-7 and max(gaps[3500:]) > 1.0


def test_benettin_close_to_published_value() -> None:
    assert benettin(20_000, 100) == pytest.approx(LORENZ_LYAPUNOV, abs=0.05)


@pytest.mark.parametrize(("r", "period"), [(2.8, 1), (3.2, 2), (3.5, 4)])
def test_logistic_periods(r: float, period: int) -> None:
    tail = logistic_tail(r, 0.2, 2000, 16)
    assert len({round(x, 6) for x in tail}) == period


def test_logistic_fixed_point() -> None:
    assert logistic_tail(2.8, 0.2, 2000, 1)[0] == pytest.approx(1 - 1 / 2.8)


def test_wrap_range() -> None:
    assert wrap(3 * math.pi + 0.1) == pytest.approx(-math.pi + 0.1)


def test_poincare_periodic_and_chaotic() -> None:
    periodic = poincare(1.35, 20, per_period=60)
    chaotic = poincare(1.5, 40, per_period=60)
    assert len({(round(t, 4), round(w, 4)) for t, w in periodic}) == 1
    assert len({(round(t, 4), round(w, 4)) for t, w in chaotic}) > 30
