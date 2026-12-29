import math

import pytest
from figures.em_model_radiation import (
    GaussOrderError,
    ci,
    cin,
    gauss_legendre,
    induced_emf,
    pattern,
    si,
)

HIGHEST_EXACT_DEGREE = 15           # 2n - 1 con n = 8


def test_gauss_legendre_is_exact_up_to_degree_2n_minus_1() -> None:
    nodes, weights = gauss_legendre(8)
    for degree in range(HIGHEST_EXACT_DEGREE + 1):
        exact = 0.0 if degree % 2 else 2 / (degree + 1)
        total = sum(w * x**degree for x, w in zip(nodes, weights, strict=True))
        assert total == pytest.approx(exact, abs=1e-13)


def test_gauss_legendre_rejects_zero_nodes() -> None:
    with pytest.raises(GaussOrderError):
        gauss_legendre(0)


def test_sine_and_cosine_integrals_match_tabulated_values() -> None:
    assert si(math.pi) == pytest.approx(1.851937052, abs=1e-8)
    assert ci(1.0) == pytest.approx(0.337403923, abs=1e-8)
    assert cin(2 * math.pi) == pytest.approx(2.437653393, abs=1e-8)


def test_half_wave_dipole_impedance_is_73_plus_j42() -> None:
    z = induced_emf(0.5, 1e-4)
    assert z.real == pytest.approx(73.08, abs=0.01)
    assert z.imag == pytest.approx(42.52, abs=0.01)


def test_pattern_is_null_on_axis_and_maximum_broadside_for_half_wave() -> None:
    assert pattern(0.5, 0.0) == 0.0
    assert pattern(0.5, math.pi / 2) == pytest.approx(1.0)
    assert pattern(0.5, math.pi / 3) < pattern(0.5, math.pi / 2)
