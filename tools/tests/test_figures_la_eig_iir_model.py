import pytest
from figures.la_eig_iir_model import iir_envelope, iir_impulse, iir_pole_modulus


def test_resonator_impulse_and_envelope() -> None:
    y = iir_impulse(4)
    assert y == pytest.approx([1.0, 1.6, 1.67, 1.248])
    assert iir_pole_modulus() == pytest.approx(0.943398, abs=1e-6)
    envelope = iir_envelope(100)
    assert all(abs(a) <= b + 1e-12 for a, b in zip(iir_impulse(100), envelope, strict=True))
