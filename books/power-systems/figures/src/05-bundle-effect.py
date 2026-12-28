"""Capítulo 5: reactancia y campo en la superficie frente al número de conductores por fase."""

import math

from figures.grid_model import OMEGA
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

MU0_2PI = 2e-7
EPS0 = 8.854187813e-12
GMR, RADIUS, SPACING = 0.0123181, 0.01521, 0.4
LAST = 4                        # el último haz lleva el rótulo debajo del punto
DMG = 11 * 2 ** (1 / 3)
U_PHASE = 400e3 / math.sqrt(3)


def bundle(n: int, r: float) -> float:
    if n == 1:
        return r
    circle = SPACING / (2 * math.sin(math.pi / n))
    return float((n * r * circle ** (n - 1)) ** (1 / n))


def reactance(n: int) -> float:
    return OMEGA * MU0_2PI * 1000 * math.log(DMG / bundle(n, GMR))


def gradient(n: int) -> float:
    """kV/cm eficaces en la superficie de cada subconductor (media del haz)."""
    charge = 2 * math.pi * EPS0 / math.log(DMG / bundle(n, RADIUS)) * U_PHASE
    return charge / n / (2 * math.pi * EPS0 * RADIUS) / 1e5


def draw() -> str:
    c = Canvas(620, 560)
    counts = [1, 2, 3, 4]
    n_ticks = ticks(counts)
    top = Plot(80, 40, 470, 170, (0.8, 4.2), (0.2, 0.5))
    top.frame(c, n_ticks, ticks([0.2, 0.3, 0.4, 0.5], 1), "conductores por fase",
              "reactancia por km (Ω/km)", x_grid=True)
    top.curve(c, [(n, reactance(n)) for n in counts], color=BLUE)
    for n in counts:
        x, y = top.px(n, reactance(n))
        c.circle(x, y, 4, fill=BLUE)
        top.note(c, n + 0.06, reactance(n) + 0.02, f"{reactance(n):.3f}".replace(".", ","),
                 color=BLUE)
    bottom = Plot(80, 320, 470, 170, (0.8, 4.2), (5, 26))
    bottom.frame(c, n_ticks, ticks([5, 10, 15, 20, 25]), "conductores por fase",
                 "campo en la superficie (kV/cm eficaces)", x_grid=True)
    for level, text in ((22.4, "Peek, nivel del mar: 22,4"), (19.4, "Peek, aire al 85 %: 19,4")):
        bottom.curve(c, [(0.8, level), (4.2, level)], color=MUTE)
        bottom.label(c, 2.6, level + 1.1, text, MUTE)
    bottom.curve(c, [(n, gradient(n)) for n in counts], color=YEL)
    for n in counts:
        x, y = bottom.px(n, gradient(n))
        c.circle(x, y, 4, fill=YEL)
        lift = 1.2 if n < LAST else -2.2
        bottom.note(c, n + 0.06, gradient(n) + lift, f"{gradient(n):.1f}".replace(".", ","),
                    color=YEL)
    return c.render()
