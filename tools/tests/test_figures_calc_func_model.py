import pytest
from figures.calc_func_model import (
    CELL_CURRENT_A,
    CELL_HOURS,
    THERMAL_V,
    cell_voltage,
    mains,
)


def test_toy_cell_goes_from_4_2_to_3_volts_and_gives_7_4_wh() -> None:
    assert cell_voltage(0.0) == pytest.approx(4.2)
    assert cell_voltage(CELL_HOURS) == pytest.approx(3.0)
    steps = 1200
    dt = CELL_HOURS / steps
    energy = sum(cell_voltage((k + 0.5) * dt) * CELL_CURRENT_A * dt for k in range(steps))
    assert energy == pytest.approx(7.398, abs=1e-3)


def test_mains_has_325_volts_peak_every_20_ms() -> None:
    assert mains(0.005) == pytest.approx(325.0)
    assert mains(0.025) == pytest.approx(325.0)


def test_thermal_voltage_at_27_celsius_is_that_of_chapter_8() -> None:
    assert pytest.approx(25.865, abs=1e-3) == THERMAL_V * 1000
    assert pytest.approx(38.66, abs=1e-2) == 1 / THERMAL_V   # g_m en mS con 1 mA
