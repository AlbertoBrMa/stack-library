import math

import pytest
from figures.em_model_constants import C0, E_CHARGE, EPS0, ETA0, K_COULOMB, MU0


def test_exact_si_constants() -> None:
    assert C0 == 299_792_458.0
    assert E_CHARGE == 1.602176634e-19


def test_measured_constants_are_consistent_with_c() -> None:
    assert 1 / math.sqrt(MU0 * EPS0) == pytest.approx(C0, rel=1e-10)
    assert MU0 / (4e-7 * math.pi) - 1 == pytest.approx(-1.3e-10, abs=0.1e-10)


def test_derived_constants() -> None:
    assert pytest.approx(376.73, abs=0.005) == ETA0
    assert pytest.approx(MU0 * C0, rel=1e-10) == ETA0
    assert pytest.approx(8.9876e9, rel=1e-4) == K_COULOMB
