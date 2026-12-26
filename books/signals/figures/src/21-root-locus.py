"""Capítulo 21: lugar de las raíces del P sobre la planta térmica, con Padé de segundo orden."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

K, TAU, THETA = 5.0, 300.0, 15.0
PADE_NUM = [THETA**2 / 12, -THETA / 2, 1.0]
PADE_DEN = [THETA**2 / 12, THETA / 2, 1.0]


def roots(coefs: list[float]) -> list[complex]:
    """Durand-Kerner, como en el capítulo."""
    a = [c / coefs[0] for c in coefs]
    n = len(a) - 1
    z = [(0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(300):
        new = []
        for i in range(n):
            value = sum(c * z[i] ** (n - k) for k, c in enumerate(a))
            new.append(z[i] - value / math.prod(z[i] - z[j] for j in range(n) if j != i))
        z = new
    return z


def closed_loop(kp: float) -> list[complex]:
    den = [TAU * PADE_DEN[0], TAU * PADE_DEN[1] + PADE_DEN[0], TAU + PADE_DEN[1], 1.0]
    num = [0.0] + [K * kp * c for c in PADE_NUM]
    return roots([d + n for d, n in zip(den, num, strict=True)])


def branches() -> list[list[complex]]:
    gains = [0.0] + [10 ** (k / 300) for k in range(-900, 901)]
    paths: list[list[complex]] = [[r] for r in closed_loop(0.0)]
    for kp in gains[1:]:
        current = closed_loop(kp)
        for path in paths:          # cada raíz sigue a la más cercana del paso anterior
            last = path[-1]
            nearest = min(current, key=lambda r: abs(r - last))
            path.append(nearest)
            current.remove(nearest)
    return paths


def draw() -> str:
    c = Canvas(560, 500)
    ax = Plot(80, 30, 420, 400, (-0.25, 0.25), (-0.3, 0.3))
    ax.frame(c, ticks((-0.2, -0.1, 0, 0.1, 0.2), 1), ticks((-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3), 1),
             "parte real (rad/s)", "parte imaginaria (rad/s)", x_grid=True)
    c.line([ax.px(0, -0.3), ax.px(0, 0.3)], color=INK, width=1.0)
    c.line([ax.px(-0.25, 0), ax.px(0.25, 0)], color=MUTE, width=1.0)
    for path in branches():
        # curve solo recorta en vertical: la rama que huye por el eje real se corta aquí.
        ax.curve(c, [(r.real, r.imag) for r in path if r.real >= ax.x_range[0]], color=BLUE)
    for p in (complex(-1 / TAU, 0), complex(-0.2, 0.11547), complex(-0.2, -0.11547)):
        x, y = ax.px(p.real, p.imag)
        c.line([(x - 6, y - 6), (x + 6, y + 6)], color=INK, width=2)
        c.line([(x - 6, y + 6), (x + 6, y - 6)], color=INK, width=2)
    for z in (complex(0.2, 0.11547), complex(0.2, -0.11547)):
        c.circle(*ax.px(z.real, z.imag), 6, fill="none", stroke=INK)
    for w in (0.107, -0.107):
        c.circle(*ax.px(0, w), 4, fill=YEL)
    ax.label(c, 0.01, 0.15, "Kp = 6,46 W/K", YEL)
    ax.label(c, -0.24, 0.26, "\N{MULTIPLICATION SIGN} polos, \N{WHITE CIRCLE} ceros", INK)
    ax.label(c, 0.03, -0.215, "semiplano derecho:", MUTE)
    ax.label(c, 0.03, -0.26, "inestable", MUTE)
    return c.render()
