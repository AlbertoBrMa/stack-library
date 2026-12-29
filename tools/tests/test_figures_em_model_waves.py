import math

import pytest
from figures.em_model_constants import C0, ETA0
from figures.em_model_waves import (
    N_GLASS,
    SIGMA_AL,
    WR90_A,
    absorption_db,
    bessel,
    fresnel,
    guide_beta,
    propagation,
    shielding_db,
    skin_depth,
    slot_db,
    snell,
    waveguide_cutoff,
    wire_current,
    zw_magnetic,
)


def test_lossless_medium_propagates_like_the_vacuum_scaled_by_its_index() -> None:
    gamma, eta = propagation(1e9, er=4.0)
    assert gamma.real == pytest.approx(0.0, abs=1e-12)
    assert gamma.imag == pytest.approx(2 * math.pi * 1e9 * 2 / C0)
    assert eta.real == pytest.approx(ETA0 / 2)


def test_good_conductor_attenuates_one_neper_per_skin_depth() -> None:
    gamma, _ = propagation(1e6, sigma=5.8e7)
    assert gamma.real * skin_depth(1e6) == pytest.approx(1.0, rel=1e-6)
    assert skin_depth(1e6) == pytest.approx(66.1e-6, rel=1e-3)


def test_bessel_series_matches_tabulated_values() -> None:
    assert bessel(0, 1.0).real == pytest.approx(0.7651976865579666, rel=1e-12)
    assert bessel(1, 1.0).real == pytest.approx(0.44005058574493355, rel=1e-12)


def test_current_is_uniform_at_low_frequency_and_crowds_the_surface_at_high() -> None:
    assert wire_current(0.0, 0.01) == pytest.approx(1.0, rel=1e-6)
    assert wire_current(1.0, 10.0) == pytest.approx(1.0)
    assert wire_current(0.5, 10.0) < 0.01


def test_thick_plate_shielding_is_absorption_plus_reflection() -> None:
    f, t = 100e6, 0.5e-3
    _, eta_m = propagation(f, sigma=SIGMA_AL)
    reflection = 20 * math.log10(abs((ETA0 + eta_m) ** 2 / (4 * ETA0 * eta_m)))
    expected = absorption_db(f, t, SIGMA_AL) + reflection
    assert shielding_db(f, t, SIGMA_AL) == pytest.approx(expected, rel=1e-6)
    assert round(shielding_db(1e6, t, SIGMA_AL)) == 159


def test_magnetic_near_field_has_low_impedance_and_shields_less() -> None:
    zw = zw_magnetic(10e3, 0.1)
    assert zw < ETA0 / 1e4
    assert shielding_db(10e3, 0.5e-3, SIGMA_AL, zw=zw) < shielding_db(10e3, 0.5e-3, SIGMA_AL)


def test_slot_rule_gives_zero_above_half_wavelength() -> None:
    assert slot_db(C0 / 0.2, 0.1) == pytest.approx(0.0, abs=1e-9)
    assert slot_db(C0 / 2.0, 0.1) == pytest.approx(20.0)
    assert slot_db(1e10, 0.1) == 0.0


def test_snell_and_total_internal_reflection() -> None:
    assert snell(1.0, N_GLASS, 0.0) == 0.0
    assert math.degrees(snell(1.0, 1.5, math.radians(30)) or 0) == pytest.approx(19.47, abs=0.01)
    assert snell(1.5, 1.0, math.radians(60)) is None


def test_fresnel_at_normal_incidence_and_brewster() -> None:
    gs, gp = fresnel(1.0, 1.5, 0.0)
    assert gs == pytest.approx(-0.2)
    assert gp == pytest.approx(-0.2)
    _, gp_brewster = fresnel(1.0, 1.5, math.atan(1.5))
    assert abs(gp_brewster) == pytest.approx(0.0, abs=1e-12)
    gs_tir, _ = fresnel(1.5, 1.0, math.radians(60))
    assert abs(gs_tir) == pytest.approx(1.0)


def test_wr90_cutoff_and_phase_constant() -> None:
    fc = waveguide_cutoff(1, 0)
    assert fc == pytest.approx(C0 / (2 * WR90_A))
    assert fc / 1e9 == pytest.approx(6.557, abs=1e-3)
    assert guide_beta(5e9, fc) == 0.0
    lam_g = 2 * math.pi / guide_beta(10e9, fc)
    assert lam_g * 1e3 == pytest.approx(39.71, abs=0.01)
