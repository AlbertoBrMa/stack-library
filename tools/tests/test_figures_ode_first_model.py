import math

import pytest
from figures.ode_first_model import (
    HEATSINK_C,
    MOSFET_K,
    MOSFET_R_GROWTH,
    MOSFET_T_REF,
    MOSFET_TJ_MAX,
    BatteryEmptyError,
    cell_current,
    cell_discharge,
    heatsink_temperature,
    logistic,
    mosfet_critical_current,
    mosfet_equilibria,
    mosfet_equilibrium_current,
    mosfet_heating,
)


def test_heatsink_matches_chapter_one() -> None:
    assert HEATSINK_C == 60.0
    assert heatsink_temperature(0.0, 25.0) == 25.0
    assert heatsink_temperature(300.0, 25.0) == pytest.approx(75 - 50 / math.e)
    assert heatsink_temperature(900.0, 75.0, power=0.0) == pytest.approx(27.489, abs=1e-3)


def test_battery_lasts_like_in_chapter_one() -> None:
    assert cell_current(1.0) == pytest.approx(1.211, abs=1e-3)
    rows = cell_discharge(10.0)
    assert rows[-1][0] == pytest.approx(2.433, abs=3e-3)
    assert rows[0][1] == pytest.approx(4.127, abs=1e-3)


def test_battery_cannot_give_huge_power() -> None:
    with pytest.raises(BatteryEmptyError):
        cell_current(0.0, power=100.0)


def test_mosfet_numbers_match_chapter_four() -> None:
    assert mosfet_critical_current() == pytest.approx(6.72, abs=5e-3)
    assert mosfet_equilibria(6.0) == pytest.approx([89.2, 348.5], abs=0.05)
    assert mosfet_equilibria(7.0) == []
    assert mosfet_equilibria(5.0)[0] == pytest.approx(50.5, abs=0.05)


def test_equilibrium_current_inverts_the_heating() -> None:
    current = mosfet_equilibrium_current(120.0)
    assert mosfet_heating(120.0, current) == pytest.approx(0.0, abs=1e-6)


def test_logistic_solution() -> None:
    assert logistic(0.0, 0.2) == 0.2
    assert logistic(2 * math.log(99), 0.01) == pytest.approx(0.99)


def test_mosfet_resistance_grows_by_the_datasheet_factor() -> None:
    span = MOSFET_TJ_MAX - MOSFET_T_REF
    assert span == 150.0
    assert math.exp(MOSFET_K * span) == pytest.approx(MOSFET_R_GROWTH)
