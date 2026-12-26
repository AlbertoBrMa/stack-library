"""Capítulo 15: polos del Butterworth de orden 4 (100 Hz a 10 kHz), exactos y redondeados."""

import cmath
import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

FS = 10_000
MARK = 6


def section(q: float, fc: float = 100) -> list[float]:
    k = math.tan(math.pi * fc / FS)
    n = 1 / (1 + k / q + k * k)
    return [1.0, 2 * (k * k - 1) * n, (1 - k / q + k * k) * n]


def multiply(p: list[float], q: list[float]) -> list[float]:
    r = [0.0] * (len(p) + len(q) - 1)
    for i, x in enumerate(p):
        for j, y in enumerate(q):
            r[i + j] += x * y
    return r


def roots(c: list[float], rounds: int = 500) -> list[complex]:
    """Durand-Kerner, como en el capítulo."""
    n = len(c) - 1
    r = [(0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(rounds):
        new = []
        for i, ri in enumerate(r):
            p = sum(ck * ri ** (n - k) for k, ck in enumerate(c))
            d = complex(1)
            for j, rj in enumerate(r):
                if j != i:
                    d *= ri - rj
            new.append(ri - p / d)
        r = new
    return r


def cross(c: Canvas, ax: Plot, z: complex, color: str) -> None:
    x, y = ax.px(z.real, z.imag)
    c.line([(x - MARK, y - MARK), (x + MARK, y + MARK)], color=color, width=2)
    c.line([(x - MARK, y + MARK), (x + MARK, y - MARK)], color=color, width=2)


def draw() -> str:
    c = Canvas(560, 460)
    ax = Plot(90, 40, 400, 340, (0.85, 1.05), (-0.085, 0.085))
    x_ticks = ticks([0.85, 0.9, 0.95, 1.0, 1.05], 2)
    y_ticks = ticks([-0.08, -0.04, 0, 0.04, 0.08], 2)
    ax.frame(c, x_ticks, y_ticks, "parte real", "parte imaginaria", x_grid=True)
    arc = [cmath.exp(1j * t) for t in [-0.09 + 0.18 * k / 100 for k in range(101)]]
    ax.curve(c, [(z.real, z.imag) for z in arc], color=MUTE)
    ax.note(c, 1.004, 0.008, "|z| = 1", color=MUTE)
    poly = multiply(section(1 / (2 * math.sin(math.pi / 8))),
                    section(1 / (2 * math.sin(3 * math.pi / 8))))
    rounded = [round(x * 2**14) / 2**14 for x in poly]
    for z in roots(poly):
        cross(c, ax, z, BLUE)
    for z in roots(rounded):
        cross(c, ax, z, YEL)
    ax.label(c, 0.855, 0.012, "exactos", BLUE)
    ax.label(c, 0.855, -0.012, "orden 4 en 14 bits", YEL)
    return c.render()
