import math

import pytest
from figures.em_model_constants import MU0
from figures.em_model_magneto import (
    ANTI_HELMHOLTZ,
    HELMHOLTZ,
    CoilPair,
    OnWireError,
    coax_field,
    elliptic_ke,
    helmholtz_constant,
    loop_field,
    solenoid_field,
    wire_pair_potential,
)


def biot_savart_loop(radius: float, rho: float, z: float, steps: int = 4000) -> tuple[float, float]:
    """Suma directa de Biot-Savart de una espira con 1 A, para contrastar la fórmula elíptica."""
    b_x = b_z = 0.0
    for k in range(steps):
        phi = 2 * math.pi * (k + 0.5) / steps
        dl = 2 * math.pi * radius / steps
        dlx, dly = -math.sin(phi) * dl, math.cos(phi) * dl
        rx, ry, rz = rho - radius * math.cos(phi), -radius * math.sin(phi), z
        r3 = (rx * rx + ry * ry + rz * rz) ** 1.5
        b_x += dly * rz / r3
        b_z += (dlx * ry - dly * rx) / r3
    return MU0 / (4 * math.pi) * b_x, MU0 / (4 * math.pi) * b_z


def test_elliptic_integrals_match_tabulated_values() -> None:
    k, e = elliptic_ke(0.5)
    assert k == pytest.approx(1.8540746773013719, rel=1e-12)
    assert e == pytest.approx(1.3506438810476755, rel=1e-12)
    assert elliptic_ke(0.0) == pytest.approx((math.pi / 2, math.pi / 2))


@pytest.mark.parametrize(("rho", "z"), [(0.03, 0.02), (0.1, 0.05), (0.07, -0.01)])
def test_loop_field_matches_a_direct_sum(rho: float, z: float) -> None:
    exact = loop_field(0.075, rho, z)
    direct = biot_savart_loop(0.075, rho, z)
    assert exact[0] == pytest.approx(direct[0], rel=1e-5, abs=1e-12)
    assert exact[1] == pytest.approx(direct[1], rel=1e-5)


def test_loop_field_on_the_axis_and_on_the_wire() -> None:
    assert loop_field(0.075, 0.0, 0.0) == pytest.approx((0.0, MU0 / (2 * 0.075)))
    with pytest.raises(OnWireError):
        loop_field(0.075, 0.075, 0.0)


def test_reference_helmholtz_matches_the_chapters() -> None:
    assert HELMHOLTZ.pair.centre(1.0) == pytest.approx(helmholtz_constant(0.075, 150))
    assert HELMHOLTZ.pair.centre(1.0) * 1e3 == pytest.approx(1.7984, abs=1e-4)
    assert HELMHOLTZ.resistance() == pytest.approx(4.85, abs=0.005)
    assert HELMHOLTZ.wire_length() == pytest.approx(141.4, abs=0.05)


def test_helmholtz_field_is_flat_and_anti_helmholtz_is_null_at_the_centre() -> None:
    pair = HELMHOLTZ.pair
    assert pair.field(1.0, 0.0, 0.015)[1] / pair.centre(1.0) == pytest.approx(0.9982, abs=1e-4)
    assert ANTI_HELMHOLTZ.centre(1.0) == pytest.approx(0.0, abs=1e-15)
    assert ANTI_HELMHOLTZ.field(1.0, 0.0, 0.015)[1] * 1e3 == pytest.approx(-0.413, abs=1e-3)


def test_a_coil_pair_is_symmetric() -> None:
    pair = CoilPair(0.05, 0.06, 10)
    up, down = pair.field(2.0, 0.02, 0.01), pair.field(2.0, 0.02, -0.01)
    assert up[1] == pytest.approx(down[1])
    assert up[0] == pytest.approx(-down[0])


def test_long_solenoid_tends_to_mu0_n_i() -> None:
    b_z = solenoid_field(0.01, 0.2, 500, 0.0, 0.0)[1]
    assert b_z / (MU0 * 500 / 0.2) == pytest.approx(0.995, abs=1e-3)


def test_coax_field_profile() -> None:
    inner, outer = 0.4191e-3, 1.475e-3
    assert coax_field(1.0, inner, inner, outer) * 1e6 == pytest.approx(477.2, abs=0.1)
    surface = coax_field(1.0, inner, inner, outer)
    assert coax_field(1.0, inner / 2, inner, outer) == pytest.approx(surface / 2)
    assert coax_field(1.0, 2 * outer, inner, outer) == 0.0


def test_wire_pair_potential_is_antisymmetric_and_undefined_on_a_wire() -> None:
    assert wire_pair_potential(1.0, 1.0, 0.0, 0.3) == pytest.approx(0.0)
    mirror = wire_pair_potential(1.0, 1.0, 0.3, 0.1)
    assert wire_pair_potential(1.0, 1.0, -0.3, 0.1) == pytest.approx(-mirror)
    with pytest.raises(OnWireError):
        wire_pair_potential(1.0, 1.0, 0.5, 0.0)
