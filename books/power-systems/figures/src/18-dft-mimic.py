"""Capítulo 18: módulo estimado con la DFT de un ciclo, con filtro mímico y sin él."""

import cmath
import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

F = 50
N = 20
FS = F * N
W = 2 * math.pi * F
TAU = 0.05
N0 = 20
SAMPLES = 100


def signal() -> list[float]:
    x = []
    for n in range(SAMPLES):
        if n < N0:
            x.append(0.1 * math.sqrt(2) * math.sin(W * n / FS))
        else:
            t = (n - N0) / FS
            x.append(math.sqrt(2) * (math.exp(-t / TAU) - math.cos(W * t)))
    return x


def mimic(x: list[float]) -> list[float]:
    tn = TAU * FS
    k = 1 / abs((1 + tn) - tn * cmath.exp(-2j * math.pi / N))
    return [k * ((1 + tn) * v - tn * p) for v, p in zip(x, [x[0], *x[:-1]], strict=True)]


def magnitudes(x: list[float]) -> list[tuple[float, float]]:
    out = []
    for n in range(N - 1, len(x)):
        window = x[n - N + 1:n + 1]
        s = sum(v * cmath.exp(-2j * math.pi * k / N) for k, v in enumerate(window))
        out.append((n * 1000 / FS, abs(s) * math.sqrt(2) / N))
    return out


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(70, 40, 540, 230, (0, 100), (0, 1.2))
    ax.frame(c, ticks(range(0, 101, 20)), ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2], 1),
             "tiempo (ms); la falta empieza a los 20 ms", "módulo estimado (A eficaces)")
    ax.curve(c, [(0, 1), (100, 1)], color=MUTE, dashed=True, width=1)
    x = signal()
    ax.curve(c, magnitudes(x), color=INK)
    ax.curve(c, magnitudes(mimic(x)), color=BLUE)
    ax.label(c, 2, 0.55, "DFT sin filtrar", INK)
    ax.label(c, 2, 0.4, "DFT tras el filtro mímico", BLUE)
    return c.render()
