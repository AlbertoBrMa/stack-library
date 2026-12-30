import cmath
import math

import pytest
from figures.prob_plot import rng
from figures.prob_proc_spectrum import (
    LengthError,
    ShortSeriesError,
    fft,
    hann,
    periodogram,
    rc_gain2,
    welch,
)


def test_fft_matches_the_direct_dft() -> None:
    x = [1.0, 2.0, 0.0, -1.0, 0.5, 3.0, -2.0, 1.5]
    n = len(x)
    direct = [sum(x[t] * cmath.exp(-2j * math.pi * k * t / n) for t in range(n)) for k in range(n)]
    for a, b in zip(fft(x), direct, strict=True):
        assert a == pytest.approx(b, abs=1e-9)


@pytest.mark.parametrize("n", [0, 3, 12])
def test_fft_rejects_lengths_that_are_not_powers_of_two(n: int) -> None:
    with pytest.raises(LengthError):
        fft([0.0] * n)


def test_periodogram_puts_a_sine_in_its_bin() -> None:
    n, fs = 64, 1.0
    x = [math.sin(2 * math.pi * 8 * t / n) for t in range(n)]
    s = periodogram(x, fs)
    assert s.segments == 1
    assert len(s.freqs) == n // 2 - 1
    peak = max(range(len(s.density)), key=s.density.__getitem__)
    assert s.freqs[peak] == pytest.approx(8 / n)
    # potencia media ½ = suma de la densidad por la resolución
    assert sum(s.density) * fs / n == pytest.approx(0.5, rel=1e-9)


def test_hann_is_zero_at_the_start_and_one_in_the_middle() -> None:
    w = hann(8)
    assert w[0] == 0.0
    assert w[4] == pytest.approx(1.0)


def test_welch_recovers_the_level_of_white_noise() -> None:
    gen = rng()
    x = [gen.gauss(0, 1) for _ in range(16384)]
    s = welch(x, 1.0, 256)
    assert s.segments == 16384 // 128 - 1
    mean = sum(s.density) / len(s.density)
    assert mean == pytest.approx(2.0, rel=0.05)  # unilateral: 2·σ²/fs


def test_rc_gain2_is_one_at_dc_and_falls() -> None:
    a = 0.9
    assert rc_gain2(0.0, a) == pytest.approx(1.0)
    assert rc_gain2(0.5, a) == pytest.approx((1 - a) ** 2 / (1 + a) ** 2)
    assert rc_gain2(0.1, a) < rc_gain2(0.01, a)


def test_welch_needs_at_least_one_whole_segment() -> None:
    with pytest.raises(ShortSeriesError):
        welch([0.0] * 100, 1.0, 256)
