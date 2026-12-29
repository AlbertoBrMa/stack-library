import pytest
from figures.em_model_radiation_mom import (
    RadiusError,
    SegmentCountError,
    dipole,
    segment_integrals,
)


def test_ramp_integral_is_half_at_the_segment_centre() -> None:
    i0, i1 = segment_integrals(0.5, 0.0, 1.0, 0.01)
    assert i1 == pytest.approx(i0 / 2)


def test_half_wave_dipole_is_close_to_the_project_value() -> None:
    z, currents = dipole(0.5, 0.001, 40)
    assert z.real == pytest.approx(85.68, abs=0.01)
    assert z.imag == pytest.approx(45.60, abs=0.01)
    assert currents[0] == currents[-1] == 0
    assert currents[5] == pytest.approx(currents[35])


def test_dipole_validates_its_arguments() -> None:
    with pytest.raises(SegmentCountError):
        dipole(0.5, 0.001, 41)
    with pytest.raises(RadiusError):
        dipole(0.5, 0.02, 40)
