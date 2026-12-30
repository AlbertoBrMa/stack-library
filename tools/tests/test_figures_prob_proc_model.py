import itertools
import math

import pytest
from figures.prob_plot import rng
from figures.prob_proc_model import (
    AR_COEF,
    AR_SIGMA_W,
    ShortSeriesError,
    allan,
    ar1,
    autocorrelation,
    bit_walk,
    colored_noises,
    ou_exact,
    pink,
    unit_steps,
    walk,
    white,
)


def test_white_uses_the_raw_generator_draws() -> None:
    a, b = rng(), rng()
    assert white(3, a, 3.0) == [b.gauss(0, 3.0) for _ in range(3)]


def test_reference_ar1_has_unit_variance() -> None:
    assert pytest.approx(1.0) == AR_SIGMA_W**2 / (1 - AR_COEF**2)


def test_colored_noises_are_immutable_and_shared() -> None:
    first, second = colored_noises(), colored_noises()
    assert first is second
    assert all(isinstance(series, tuple) for series in first)


def test_white_is_reproducible_with_the_same_seed() -> None:
    assert white(50, rng()) == white(50, rng())


def test_white_has_the_requested_variance() -> None:
    x = white(20000, rng(), sigma=2.0)
    var = sum(v * v for v in x) / len(x)
    assert var == pytest.approx(4.0, rel=0.05)


def test_ar1_starts_stationary_with_unit_variance() -> None:
    a = 0.9
    x = ar1(40000, a, math.sqrt(1 - a * a), rng())
    var = sum(v * v for v in x) / len(x)
    assert var == pytest.approx(1.0, rel=0.1)
    assert autocorrelation(x, 1)[1] == pytest.approx(a, abs=0.02)


def test_walk_is_the_running_sum() -> None:
    assert walk([1.0, -2.0, 0.5]) == [1.0, -1.0, -0.5]


def test_autocorrelation_of_a_constant_step_pattern() -> None:
    rho = autocorrelation([1.0, -1.0] * 50, 2)
    assert rho[0] == 1.0
    assert rho[1] == pytest.approx(-0.99)
    assert rho[2] == pytest.approx(0.98)


def test_autocorrelation_needs_more_samples_than_lags() -> None:
    with pytest.raises(ShortSeriesError):
        autocorrelation([1.0, 2.0], 2)


def test_allan_of_alternating_blocks() -> None:
    # bloques de media 0 y 2 alternados: saltos de ±2 → sigma = raíz de 4/2
    x = [0.0, 0.0, 2.0, 2.0] * 4
    assert allan(x, 2) == pytest.approx(math.sqrt(2))


def test_allan_falls_as_one_over_root_m_for_white_noise() -> None:
    x = white(32768, rng())
    ratio = allan(x, 1) / allan(x, 64)
    assert ratio == pytest.approx(8.0, rel=0.15)


def test_allan_needs_two_blocks() -> None:
    with pytest.raises(ShortSeriesError):
        allan([1.0, 2.0, 3.0], 2)


def test_unit_steps_reads_bits_from_the_lowest() -> None:
    assert unit_steps(0b0110, 4) == [-1, 1, 1, -1]


def test_bit_walk_starts_at_zero_and_moves_by_one() -> None:
    s = bit_walk(200, rng())
    assert s[0] == 0
    assert len(s) == 201
    assert all(abs(b - a) == 1 for a, b in itertools.pairwise(s))


def test_ou_exact_keeps_the_stationary_sigma() -> None:
    x = ou_exact(40000, 0.5, 3.0, rng())
    sd = math.sqrt(sum(v * v for v in x) / len(x))
    assert sd == pytest.approx(3.0, rel=0.05)


def test_pink_has_ten_unit_components() -> None:
    x = pink(4096, rng())
    assert len(x) == 4096
    var = sum(v * v for v in x) / len(x)
    assert 2.0 < var < 20.0  # varianza teórica 10, pero las memorias largas no promedian
