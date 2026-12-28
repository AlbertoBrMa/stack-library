import pytest
from figures.inst_model_common import U_PHASE
from figures.inst_model_neutral import (
    SHOP_NIGHT_W,
    STREET_CASE_W,
    floating_neutral,
    load_voltages,
    phase_sources,
)


def test_broken_neutral_case_matches_chapter_26() -> None:
    assert [round(v, 1) for v in load_voltages(STREET_CASE_W)] == [334.6, 136.9, 262.9]
    assert round(abs(floating_neutral(STREET_CASE_W)), 1) == 117.1


def test_night_shop_matches_chapter_18() -> None:
    assert [round(v) for v in load_voltages(SHOP_NIGHT_W)] == [231, 169, 328]


def test_balanced_loads_keep_the_neutral_in_place() -> None:
    assert abs(floating_neutral((2000.0, 2000.0, 2000.0))) < 1e-9
    assert load_voltages((2000.0, 2000.0, 2000.0)) == pytest.approx([U_PHASE] * 3)


def test_a_lonely_load_takes_its_phase_voltage_to_the_centre() -> None:
    assert floating_neutral((1000.0, 1e-9, 1e-9)) == pytest.approx(phase_sources()[0], abs=1e-3)
    assert load_voltages((1000.0, 1e-9, 1e-9))[0] == pytest.approx(0, abs=1e-3)
