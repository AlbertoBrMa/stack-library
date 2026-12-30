import math

import pytest
from figures.calc_model_rc import (
    TAU_S,
    rc_charge_from,
    rc_charge_millicoulombs,
    rc_charge_slope,
    rc_charge_voltage,
    rc_charging_rate,
    rc_current_ma,
    rc_discharge_voltage,
    rc_discharging_rate,
)
from figures.calc_vector_ode import euler


def test_reference_rc_matches_the_book() -> None:
    assert pytest.approx(1.0) == TAU_S
    assert rc_charge_voltage(1.0) == pytest.approx(3.1606, abs=1e-4)
    assert rc_discharge_voltage(1.0) == pytest.approx(5 * math.exp(-1))
    assert rc_current_ma(0.0) == pytest.approx(0.5)
    assert rc_charge_millicoulombs(2.0) == pytest.approx(0.43233, abs=1e-5)
    assert rc_charge_millicoulombs(1.0) == pytest.approx(0.3160602794, rel=1e-9)


def test_slope_and_current_are_the_derivatives_of_voltage_and_charge() -> None:
    h = 1e-6
    for t in (0.0, 1.0, 3.0):
        dv = (rc_charge_voltage(t + h) - rc_charge_voltage(t - h)) / (2 * h)
        dq = (rc_charge_millicoulombs(t + h) - rc_charge_millicoulombs(t - h)) / (2 * h)
        assert rc_charge_slope(t) == pytest.approx(dv, rel=1e-8)
        assert rc_current_ma(t) == pytest.approx(dq, rel=1e-7)


def test_rc_charge_from_solves_the_equation() -> None:
    h = 1e-6
    for t in (0.0, 0.7, 2.0):
        slope = (rc_charge_from(t + h, 8.0) - rc_charge_from(t - h, 8.0)) / (2 * h)
        assert slope == pytest.approx(rc_charging_rate(t, rc_charge_from(t, 8.0)), abs=1e-6)
    assert rc_charge_from(0.0, 2.0) == 2.0
    assert rc_charge_from(1.0, 0.0) == pytest.approx(rc_charge_voltage(1.0))


def test_euler_matches_the_tables_of_chapter_25() -> None:
    charge = euler(rc_charging_rate, 0.0, 0.0, 0.5, 6)
    assert [round(v, 4) for _, v in charge[:4]] == [0.0, 2.5, 3.75, 4.375]
    unstable = euler(rc_discharging_rate, 0.0, 5.0, 2.5, 6)
    assert round(unstable[-1][1], 2) == 56.95
    assert unstable[-1][0] == 15.0
