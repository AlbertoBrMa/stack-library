import math

import pytest
from figures.em_model_coax import (
    COAX_A,
    COAX_B,
    COAX_C_DATASHEET,
    COAX_ER,
    COAX_INNER_D,
    COAX_OUTER_D,
    COAX_VELOCITY_DATASHEET,
    COAX_Z0_DATASHEET,
    coax_capacitance,
    coax_log_ratio,
    coax_z0,
)
from figures.em_model_constants import C0, EPS0, MU0


def test_radii_are_half_the_datasheet_diameters() -> None:
    assert (COAX_A, COAX_B) == (COAX_INNER_D / 2, COAX_OUTER_D / 2)
    assert coax_log_ratio() == math.log(COAX_OUTER_D / COAX_INNER_D)


def test_calculated_values_are_close_to_the_nominal_ones() -> None:
    assert coax_capacitance() * 1e12 == pytest.approx(99.48, abs=0.01)
    assert coax_capacitance() / COAX_C_DATASHEET - 1 == pytest.approx(0.064, abs=1e-3)
    assert coax_z0() == pytest.approx(50.3, abs=0.01)
    assert coax_z0() / COAX_Z0_DATASHEET == pytest.approx(0.967, abs=1e-3)
    assert 1 / math.sqrt(COAX_ER) == pytest.approx(COAX_VELOCITY_DATASHEET, abs=0.01)


def test_z0_is_root_of_l_over_c() -> None:
    inductance = MU0 / (2 * math.pi) * coax_log_ratio()
    assert coax_z0() == pytest.approx(math.sqrt(inductance / coax_capacitance()))
    assert 1 / math.sqrt(inductance * coax_capacitance()) == pytest.approx(C0 / math.sqrt(COAX_ER))
    assert coax_capacitance(1.0, math.e, 1.0) == pytest.approx(2 * math.pi * EPS0)
