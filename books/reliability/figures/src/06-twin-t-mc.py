"""Capítulo 6: respuesta de treinta filtros de doble T con componentes al azar."""

import cmath
import math
import random

from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

F0 = 1 / (2 * math.pi * 10e3 * 10e-9)
FS = logspace(1200, 2100, 900)


def solve(a: list[list[complex]], b: list[complex]) -> list[complex]:
    """Eliminación de Gauss con pivote parcial para un sistema pequeño."""
    n = len(b)
    m = [[*row, b[i]] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            m[r] = [x - f * y for x, y in zip(m[r], m[i], strict=True)]
    x = [0j] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def gain_db(f: float, r: list[float], c: list[float]) -> float:
    """Nudos a, b y out con la entrada a 1 V; r = R1, R2, R3 y c = C1, C2, C3 (los de 2C y R/2)."""
    s = 2j * math.pi * f
    g1, g2, g3 = 1 / r[0], 1 / r[1], 1 / r[2]
    y1, y2, y3 = s * c[0], s * c[1], s * c[2]
    gl = 1e-7
    a = [[g1 + g2 + y3, 0, -g2], [0, y1 + y2 + g3, -y2], [-g2, -y2, g2 + y2 + gl]]
    out = solve([[complex(v) for v in row] for row in a], [g1, y1, 0])[2]
    return 20 * math.log10(max(abs(out), 1e-6)) if cmath.isfinite(out) else -120.0


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 30, 520, 300, (1200, 2100), (-80, 0), x_log=True)
    x_ticks = ticks([1200, 1400, 1600, 1800, 2000], unit="Hz")
    ax.frame(c, x_ticks, ticks(range(-80, 1, 20), unit="dB"), "frecuencia", "atenuación",
             x_grid=True)
    azar = random.Random(6)  # noqa: S311 (sorteos de la figura, con semilla fija)
    for _ in range(30):
        def g(n: float, tol: float) -> float:
            return n * (1 + tol / 3 * azar.gauss(0, 1))
        r = [g(10e3, 0.01), g(10e3, 0.01), 1 / (1 / g(10e3, 0.01) + 1 / g(10e3, 0.01))]
        cs = [g(10e-9, 0.05), g(10e-9, 0.05), g(10e-9, 0.05) + g(10e-9, 0.05)]
        ax.curve(c, [(f, gain_db(f, r, cs)) for f in FS], color=MUTE, width=0.8)
    nominal = [10e3, 10e3, 5e3], [10e-9, 10e-9, 20e-9]
    ax.curve(c, [(f, gain_db(f, *nominal)) for f in FS], color=BLUE, width=2)
    c.line([ax.px(F0, -80), ax.px(F0, 0)], color=MUTE, dashed=True)
    ax.label(c, F0 * 1.04, -6, "f₀ = 1591 Hz", MUTE)
    ax.label(c, 1230, -50, "nominal", BLUE)
    ax.label(c, 1230, -60, "30 filtros al azar", MUTE)
    return c.render()
