import math

import pytest
from figures.grid_model_relays import (
    CURVES,
    INSTANTANEOUS_S,
    R0,
    R1,
    R2,
    CurveError,
    Relay,
    iec_time,
)


@pytest.mark.parametrize(
    ("curve", "multiple", "expected"),
    # Tiempos con TMS = 1 de la fórmula de la IEC 60255-151 (los de las tablas de los fabricantes).
    [("NI", 2.0, 10.029), ("VI", 2.0, 13.5), ("EI", 2.0, 26.667),
     ("NI", 10.0, 2.971), ("VI", 10.0, 1.5), ("EI", 10.0, 0.808)],
)
def test_iec_time_matches_the_standard(curve: str, multiple: float, expected: float) -> None:
    assert iec_time(multiple, 1.0, curve) == pytest.approx(expected, abs=1e-3)


def test_curves_carry_the_constants_of_the_standard() -> None:
    assert CURVES["NI"] == (0.14, 0.02)
    assert CURVES["VI"].k == 13.5 and CURVES["EI"].alpha == 2.0


def test_iec_time_scales_with_tms_and_does_not_start_below_the_setting() -> None:
    assert iec_time(10.0, 0.1) == pytest.approx(iec_time(10.0, 1.0) / 10)
    assert iec_time(1.0, 0.1) == math.inf
    assert iec_time(0.5, 0.1, "EI") == math.inf


def test_iec_time_rejects_unknown_curves() -> None:
    with pytest.raises(CurveError):
        iec_time(2.0, 1.0, "LI")


def test_relay_uses_its_instantaneous_above_the_setting() -> None:
    assert R1.time(5.0) == INSTANTANEOUS_S
    assert R1.time(3.0) == pytest.approx(iec_time(3.0 / 0.360, 0.14))
    assert R1.inverse_time(5.0) > INSTANTANEOUS_S
    assert R2.time(20.0) == R2.inverse_time(20.0)


def test_relays_are_coordinated_downstream_first() -> None:
    for current in (0.5, 1.257, 3.031):
        assert R2.time(current) < R1.time(current)
    assert R1.time(9.65) < R0.time(9.65)


def test_relay_labels_come_from_the_settings() -> None:
    assert R1.label == "R1: 360 A, TMS 0,14"
    assert R0.label == "R0: 1400 A, TMS 0,11"
    assert R1.curve_label == "curva de R1: NI, 360 A, TMS 0,14"
    assert R1.instantaneous_label() == "50: 3,94 kA"
    assert R1.instantaneous_label("50 de R1") == "50 de R1: 3,94 kA"
    assert Relay("R9", 0.1, 0.1).instantaneous_label() == ""
