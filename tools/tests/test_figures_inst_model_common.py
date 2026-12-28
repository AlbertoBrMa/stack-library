import math

import pytest
from figures.grid_model import F_HZ as GRID_F_HZ
from figures.inst_model_common import (
    C_FACTOR,
    F_HZ,
    U0_SC,
    U_LINE,
    U_PHASE,
    ik_phase_neutral,
)


def test_the_two_phase_voltages_differ_on_purpose() -> None:
    assert U_PHASE == 230
    assert round(U0_SC, 2) == 230.94
    assert U0_SC * math.sqrt(3) == pytest.approx(U_LINE)
    assert F_HZ == GRID_F_HZ


def test_phase_neutral_short_circuit_uses_the_iec_60909_voltage() -> None:
    assert ik_phase_neutral(1j, "max") == pytest.approx(C_FACTOR["max"] * U0_SC)
    assert ik_phase_neutral(1.0, "min") < ik_phase_neutral(1.0, "max")
