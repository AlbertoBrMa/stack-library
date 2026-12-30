import math

import pytest
from figures.ode_model_ref import damped_pendulum
from figures.ode_phase import jacobian, real_eigen
from figures.ode_phase_model import (
    CENTER,
    FOCUS,
    GEN_PMAX,
    JORDAN,
    NODE,
    SADDLE,
    STAR,
    WIEN_C,
    WIEN_K0,
    WIEN_K3,
    WIEN_R,
    competition,
    generator,
    generator_equilibria,
    hidden_focus,
    seir,
    wien,
)
from figures.ode_phase_model import (
    GEN_D as DAMPING,
)


def _trace_det(a: tuple[tuple[float, float], tuple[float, float]]) -> tuple[float, float]:
    return a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]


def test_chapter_ten_matrices_have_their_type() -> None:
    assert _trace_det(NODE) == (-6.0, 8.0)
    assert _trace_det(SADDLE)[1] < 0
    tr, det = _trace_det(FOCUS)
    assert tr < 0 and tr * tr < 4 * det
    assert _trace_det(CENTER) == (0.0, 4.0)
    tr, det = _trace_det(JORDAN)
    assert tr * tr == 4 * det and JORDAN[0][1] != 0
    assert _trace_det(STAR) == (-4.0, 4.0)


def test_damped_pendulum_rests_hanging() -> None:
    assert damped_pendulum(0.0, (0.0, 0.0)) == (0.0, 0.0)
    assert damped_pendulum(0.0, (0.0, 2.0)) == (2.0, -1.0)


def test_hidden_focus_is_a_linear_center() -> None:
    (a, b), (c, d) = jacobian(lambda t, y: hidden_focus(-1.0)(t, y), (0.0, 0.0))
    assert (a, b, c, d) == pytest.approx((0.0, -1.0, 1.0, 0.0), abs=1e-9)
    x, y = 0.6, 0.8
    fx, fy = hidden_focus(1.0)(0.0, (x, y))
    assert x * fx + y * fy == pytest.approx(1.0)        # r·r' = a·r⁴ con r = 1


def test_generator_equilibria_match_chapter_eleven() -> None:
    d0, du = generator_equilibria()
    assert math.degrees(d0) == pytest.approx(31.66, abs=0.01)
    assert math.degrees(du) == pytest.approx(148.34, abs=0.01)
    assert pytest.approx(1.524, abs=1e-3) == GEN_PMAX
    f = generator(DAMPING)
    assert f(0.0, (d0, 0.0)) == pytest.approx((0.0, 0.0), abs=1e-9)


def test_generator_linearization_is_a_focus_and_a_saddle() -> None:
    d0, du = generator_equilibria()
    (_a, _b), (c, d) = jacobian(generator(DAMPING), (d0, 0.0))
    assert d == pytest.approx(-0.375) and c < 0
    eig = real_eigen(jacobian(generator(DAMPING), (du, 0.0)))
    assert [lam for lam, _v in eig] == pytest.approx([-7.3271, 6.9521], abs=1e-3)


def test_wien_oscillates_at_the_bridge_frequency() -> None:
    assert pytest.approx(0.2) == WIEN_K0 - 3
    assert math.sqrt(4 * (WIEN_K0 - 3) / (3 * WIEN_K3)) == pytest.approx(1.0)
    assert 1 / (2 * math.pi * WIEN_R * WIEN_C) == pytest.approx(1061.0, abs=0.1)
    assert wien(0.0, (0.0, 0.0)) == (0.0, 0.0)


def test_competition_equilibria() -> None:
    for point in ((0.0, 0.0), (3.0, 0.0), (0.0, 2.0), (1.0, 1.0)):
        assert competition(0.0, point) == (0.0, 0.0)


def test_seir_conserves_the_population() -> None:
    rates = seir(0.0, (0.9, 0.05, 0.03, 0.02))
    assert sum(rates) == pytest.approx(0.0, abs=1e-15)
    assert rates[0] < 0
