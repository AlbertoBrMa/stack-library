import cmath
import math

import pytest
from figures.em_model_coax import COAX_ER, DATASHEET_DB_100FT, FT_PER_100, coax_z0
from figures.em_model_constants import EPS0, MU0
from figures.em_model_waves_coax import (
    coax_rlgc,
    loss_db_per_100m,
    reflection,
    toward_generator,
    vswr,
)


def test_reference_coax_per_metre_values() -> None:
    p = coax_rlgc(10e6)
    assert p.capacitance * 1e12 == pytest.approx(99.48, abs=0.01)
    assert p.inductance * 1e9 == pytest.approx(251.7, abs=0.1)
    assert p.inductance * p.capacitance == pytest.approx(MU0 * EPS0 * COAX_ER)
    assert coax_z0() == pytest.approx(math.sqrt(p.inductance / p.capacitance))
    assert coax_z0() == pytest.approx(50.3, abs=0.01)


def test_conductor_loss_grows_with_root_f_and_dielectric_with_f() -> None:
    low_cu, low_d = loss_db_per_100m(1e6)
    high_cu, high_d = loss_db_per_100m(100e6)
    assert high_cu / low_cu == pytest.approx(10.0)
    assert high_d / low_d == pytest.approx(100.0)


def test_model_tracks_the_datasheet_at_low_frequency_and_falls_short_above() -> None:
    sheet = {f: db / FT_PER_100 * 100 for f, db in DATASHEET_DB_100FT}
    assert sum(loss_db_per_100m(10e6)) == pytest.approx(sheet[10e6], rel=0.05)
    assert sum(loss_db_per_100m(1e9)) < 0.85 * sheet[1e9]


def test_low_loss_approximation_matches_the_exact_propagation_constant() -> None:
    f = 100e6
    p = coax_rlgc(f)
    w = 2 * math.pi * f
    gamma = cmath.sqrt((p.resistance + 1j * w * p.inductance)
                       * (p.conductance + 1j * w * p.capacitance))
    exact = gamma.real * 20 * math.log10(math.e) * 100
    assert sum(loss_db_per_100m(f)) == pytest.approx(exact, rel=1e-4)


def test_smith_chart_landmarks() -> None:
    assert reflection(1) == 0
    assert reflection(0) == -1
    assert reflection(complex(2, 1)) == pytest.approx(complex(1, 1) / complex(3, 1))
    assert vswr(reflection(complex(2, 1))) == pytest.approx(2.618, abs=1e-3)


def test_half_wavelength_is_a_full_turn_and_quarter_inverts() -> None:
    gamma = reflection(complex(2, 1))
    assert toward_generator(gamma, 0.5) == pytest.approx(gamma)
    z_quarter = (1 + toward_generator(gamma, 0.25)) / (1 - toward_generator(gamma, 0.25))
    assert z_quarter == pytest.approx(1 / complex(2, 1))


def test_stub_point_of_chapter_23_has_unit_conductance() -> None:
    g = toward_generator(reflection(complex(2, 1)), 0.1988)
    admittance = (1 - g) / (1 + g)
    assert admittance.real == pytest.approx(1.0, abs=1e-3)
    assert admittance.imag == pytest.approx(1.0, abs=1e-2)
