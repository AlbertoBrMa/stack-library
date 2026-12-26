"""Capítulo 13: posición de los polos en el plano z y la respuesta al impulso de cada uno."""

import cmath
import math

from figures.plot_axes import Plot
from figures.sig_discrete import signed_stems, zplane
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

THETA = math.radians(36)
CASES: list[tuple[str, complex]] = [
    ("A", 0.5 + 0j),
    ("B", 0.9 + 0j),
    ("C", -0.7 + 0j),
    ("D", cmath.rect(0.9, THETA)),
    ("E", 1.05 + 0j),
]
CENTER = (180.0, 190.0)
RADIUS = 115.0


def impulse(p: complex, count: int = 20) -> list[float]:
    """Respuesta al impulso de un polo real, o de la pareja conjugada si p es complejo."""
    if p.imag == 0:
        return [p.real**n for n in range(count)]
    r, th = abs(p), cmath.phase(p)
    return [r**n * math.sin(th * (n + 1)) / math.sin(th) for n in range(count)]


def draw() -> str:
    c = Canvas(680, 400)
    zplane(c, CENTER, RADIUS, [p for _, p in CASES] + [cmath.rect(0.9, -THETA)], extent=1.45)
    bold = TextStyle(size=SMALL_SIZE, weight="700", color=BLUE)
    offsets = {"A": (0, -16), "B": (0, -16), "C": (0, -16), "D": (12, -12), "E": (12, -16)}
    for name, p in CASES:
        dx, dy = offsets[name]
        c.text(CENTER[0] + p.real * RADIUS + dx, CENTER[1] - p.imag * RADIUS + dy, name, bold)
    c.text(CENTER[0], 385, "plano z", TextStyle(size=SMALL_SIZE, color=MUTE))
    for row, (name, p) in enumerate(CASES):
        h = impulse(p)
        top = 22 + row * 74
        peak = max(abs(v) for v in h)
        ax = Plot(380, top, 280, 52, (-0.5, 19.5), (-peak * 1.1, peak * 1.1))
        c.line([ax.px(-0.5, 0), ax.px(19.5, 0)], color=MUTE, width=1)
        signed_stems(ax, c, list(enumerate(h)), color=INK)
        c.text(362, top + 26, name, TextStyle(weight="700", color=BLUE))
    c.text(520, 392, "respuesta al impulso, 20 muestras", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
