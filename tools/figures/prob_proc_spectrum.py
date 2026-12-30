"""Espectros de los capítulos 18 y 19 de *Probabilidad*: FFT, periodograma y Welch.

Son las funciones de los capítulos (la FFT iterativa del capítulo 6 de *Señales y control*),
con los factores de giro y la ventana de Hann redondeados con `steady` para que las figuras no
dependan del último bit de cos y sin.

- `fft`: FFT radix-2 iterativa;
- `periodogram`: densidad unilateral de una sola FFT, sin ventana;
- `welch`: densidad unilateral promediando trozos con ventana de Hann y solape del 50 %;
- `rc_gain2`: |H|² del RC discreto y[n] = a·y[n-1] + (1 - a)·x[n].
"""

import cmath
import math
from collections.abc import Sequence
from dataclasses import dataclass

from figures.ode_plot import steady
from figures.prob_proc_model import ShortSeriesError


class LengthError(ValueError):
    def __init__(self, n: int) -> None:
        super().__init__(f"la FFT radix-2 necesita una potencia de dos, no {n} muestras")


@dataclass(frozen=True)
class Spectrum:
    """Densidad unilateral en las frecuencias `freqs` (sin los bins de continua y de Nyquist)."""

    freqs: list[float]
    density: list[float]
    segments: int


def _reverse_bits(i: int, bits: int) -> int:
    r = 0
    for _ in range(bits):
        r = (r << 1) | (i & 1)
        i >>= 1
    return r


def _twiddle(k: int, n: int) -> complex:
    angle = -2 * math.pi * k / n
    return complex(steady(math.cos(angle)), steady(math.sin(angle)))


def fft(x: Sequence[float]) -> list[complex]:
    n = len(x)
    if n == 0 or n & (n - 1):
        raise LengthError(n)
    bits = n.bit_length() - 1
    a = [complex(x[_reverse_bits(i, bits)]) for i in range(n)]
    turns = [_twiddle(k, n) for k in range(n // 2)]
    size = 2
    while size <= n:
        half, stride = size // 2, n // size
        for start in range(0, n, size):
            for k in range(half):
                t = turns[k * stride] * a[start + k + half]
                a[start + k + half] = a[start + k] - t
                a[start + k] += t
        size *= 2
    return a


def periodogram(x: Sequence[float], fs: float) -> Spectrum:
    """2·|X[m]|²/(fs·N) para m = 1…N/2 - 1: el periodograma unilateral de una FFT."""
    n = len(x)
    spectrum = fft(x)
    bins = range(1, n // 2)
    density = [2 * abs(spectrum[m]) ** 2 / (fs * n) for m in bins]
    return Spectrum([m * fs / n for m in bins], density, 1)


def hann(n: int) -> list[float]:
    return [steady(0.5 - 0.5 * math.cos(2 * math.pi * i / n)) for i in range(n)]


def welch(x: Sequence[float], fs: float, length: int) -> Spectrum:
    """Welch con Hann y solape del 50 %, restando la media de cada trozo; bins 1…length/2 - 1.

    Lanza `ShortSeriesError` si la serie no llega a un trozo entero.
    """
    if len(x) < length:
        raise ShortSeriesError(len(x), length)
    window = hann(length)
    energy = sum(w * w for w in window)
    acc = [0.0] * (length // 2 + 1)
    segments = 0
    for start in range(0, len(x) - length + 1, length // 2):
        piece = x[start:start + length]
        mean = sum(piece) / length
        spectrum = fft([(v - mean) * w for v, w in zip(piece, window, strict=True)])
        for i in range(length // 2 + 1):
            acc[i] += abs(spectrum[i]) ** 2
        segments += 1
    scale = 2 / (segments * fs * energy)
    bins = range(1, length // 2)
    return Spectrum([i * fs / length for i in bins], [acc[i] * scale for i in bins], segments)


def rc_gain2(f: float, a: float) -> float:
    """|H(f)|² del RC discreto con coeficiente a, con f en ciclos por muestra."""
    return steady((1 - a) ** 2 / abs(1 - a * cmath.exp(-2j * math.pi * f)) ** 2)


__all__ = [
    "LengthError", "ShortSeriesError", "Spectrum", "fft", "hann", "periodogram", "rc_gain2",
    "welch",
]
