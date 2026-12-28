"""Capítulo 14: una corriente por una sola fase como suma de tres ternas simétricas."""

import cmath
import math

from figures.phasor import Phasor, PhasorFrame, draw_phasors
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

A = cmath.rect(1, 2 * math.pi / 3)
I1 = cmath.rect(1, math.radians(-80))
SCALE = 52.0                     # px por kA
PANEL = 165.0
COLORS = (BLUE, YEL, INK)        # fases a, b y c
NEGLIGIBLE = 1e-9                # kA: un fasor nulo no se dibuja


def _panel(c: Canvas, x: float, title: str, a: complex, b: complex, d: complex,
           scale: float = SCALE) -> None:
    origin = (x + PANEL / 2, 105.0)
    c.text(x + PANEL / 2, 18, title, TextStyle(size=14))
    items = []
    for name, value, color in zip("abc", (a, b, d), COLORS, strict=True):
        if abs(value) > NEGLIGIBLE:
            items.append(Phasor(value, name, color=color))
    draw_phasors(c, PhasorFrame(origin, scale), items)
    c.circle(*origin, 2.5, fill=MUTE)


def draw() -> str:
    c = Canvas(4 * PANEL, 235)
    _panel(c, 0, "directa", I1, A ** 2 * I1, A * I1)
    _panel(c, PANEL, "inversa", I1, A * I1, A ** 2 * I1)
    c.text(2.5 * PANEL, 18, "homopolar", TextStyle(size=14))
    origin = (2.5 * PANEL, 105.0)
    draw_phasors(c, PhasorFrame(origin, SCALE), [Phasor(I1, "a = b = c", color=BLUE)])
    c.circle(*origin, 2.5, fill=MUTE)
    _panel(c, 3 * PANEL, "suma", 3 * I1, 0j, 0j, scale=SCALE / 3 * 1.3)
    c.text(3.5 * PANEL, 198, "b = c = 0", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(2 * PANEL, 224, "1 kA por terna (a: azul, b: amarillo, c: negro); "
           "la suma, a otra escala",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
