"""Tests de `figures.ode_num_symplectic`: los métodos del capítulo 17 y sus medidas."""

import pytest
from figures.ode_num_symplectic import (
    Step,
    advect,
    band,
    blob,
    energy_error,
    orbit,
    osc_euler,
    osc_rk4,
    osc_symplectic,
    osc_verlet,
    pend_euler,
    pend_rk4,
    pend_symplectic,
    pend_verlet,
    shoelace,
)


def _radius2(point: tuple[float, float]) -> float:
    return point[0] ** 2 + point[1] ** 2


def test_oscillator_one_step_factors() -> None:
    assert _radius2(osc_euler(0.0, 1.0, 0.5)) == pytest.approx(1.25)
    assert _radius2(osc_rk4(0.0, 1.0, 0.5)) == pytest.approx(0.99979, abs=1e-5)


def test_symplectic_oscillator_keeps_modified_energy() -> None:
    h = 0.5
    for x, y in orbit(osc_symplectic, (0.0, 1.0), h, 500):
        assert x * x + y * y - h * x * y == pytest.approx(1.0)


def test_verlet_oscillator_stays_near_circle() -> None:
    radii = [_radius2(p) for p in orbit(osc_verlet, (0.0, 1.0), 0.5, 2000)]
    assert min(radii) > 0.93 and max(radii) <= 1.0 + 1e-12


def test_shoelace_unit_square() -> None:
    assert shoelace([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]) == 1.0


def test_blob_area_close_to_ellipse() -> None:
    assert shoelace(blob((1.0, 0.0), (0.2, 0.6), 400)) == pytest.approx(0.12 * 3.14159, rel=1e-3)


@pytest.mark.parametrize(("step", "ratio"), [(pend_symplectic, 1.0), (pend_verlet, 1.0),
                                             (pend_euler, 2.29186)])
def test_pendulum_area_ratio(step: Step, ratio: float) -> None:
    start = blob((1.0, 0.0), (0.2, 0.6), 400)
    moved = advect(step, start, 0.05, 60)
    assert shoelace(moved) / shoelace(start) == pytest.approx(ratio, abs=1e-4)


def test_energy_error_rk4_drifts_and_verlet_does_not() -> None:
    rk4 = energy_error(pend_rk4, (2.0, 0.0), 0.05, 10_000)
    verlet = energy_error(pend_verlet, (2.0, 0.0), 0.05, 10_000)
    assert rk4[-1] == pytest.approx(-3.6e-3, rel=0.05)
    assert min(verlet) > -0.017 and max(verlet) < 0.001


def test_band_min_max_per_bin() -> None:
    assert band([1.0, 3.0, 2.0, 5.0, 4.0], 2) == [(1.0, 3.0), (4.0, 5.0)]
