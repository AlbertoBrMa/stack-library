import math

import pytest
from figures.ode_pde_model import (
    ALPHA,
    FIN_M,
    LENGTH,
    PLUCK_POINT,
    STRING_C,
    STRING_LENGTH,
    THETA_BASE,
    U0,
    cooling_series,
    dalembert,
    fin_steady,
    fin_transient,
    mode_amplitude,
    mode_tau,
    pluck_shape,
)


def test_reference_fin_matches_chapter_20() -> None:
    assert pytest.approx(8.601e-5, rel=1e-4) == ALPHA
    assert pytest.approx(7.255, abs=1e-3) == FIN_M
    assert mode_tau(1) == pytest.approx(11.78, abs=1e-2)
    assert mode_amplitude(1, 0.0) == pytest.approx(240 / math.pi)
    assert mode_amplitude(2, 0.0) == 0.0


def test_cooling_series_matches_the_table_of_chapter_20() -> None:
    assert cooling_series(LENGTH / 2, 5.0) == pytest.approx(49.4146, abs=1e-4)
    assert cooling_series(LENGTH / 2, 20.0) == pytest.approx(13.9876, abs=1e-4)
    assert cooling_series(LENGTH / 2, 0.1) == pytest.approx(U0, abs=1e-4)


def test_fin_steady_solves_the_fin_equation_with_its_conditions() -> None:
    h = 1e-5
    x = 0.042
    second = (fin_steady(x + h) - 2 * fin_steady(x) + fin_steady(x - h)) / h**2
    assert second / fin_steady(x) == pytest.approx(FIN_M**2, rel=1e-4)
    assert fin_steady(0.0) == pytest.approx(THETA_BASE)
    assert fin_steady(LENGTH) == pytest.approx(47.06, abs=1e-2)


def test_fin_transient_starts_cold_and_ends_at_the_steady_state() -> None:
    assert fin_transient(LENGTH, 1.0) == pytest.approx(0.0, abs=1e-6)
    assert fin_transient(LENGTH, 60.0) == pytest.approx(33.63, abs=1e-2)
    assert fin_transient(LENGTH, 3000.0) == pytest.approx(fin_steady(LENGTH), abs=1e-9)


def test_string_matches_chapter_22() -> None:
    assert pytest.approx(143.0) == STRING_C
    assert pluck_shape(PLUCK_POINT) == pytest.approx(2.0)
    assert dalembert(0.1, 0.0) == pytest.approx(1.53846, abs=1e-5)
    assert dalembert(0.5, 0.0037) == pytest.approx(-0.95288, abs=1e-5)
    period = 2 * STRING_LENGTH / STRING_C
    assert dalembert(0.2, period) == pytest.approx(pluck_shape(0.2))
    assert dalembert(STRING_LENGTH - 0.2, period / 2) == pytest.approx(-pluck_shape(0.2))
