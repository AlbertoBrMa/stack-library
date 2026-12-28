"""Capítulo 23: el modo electromecánico al subir la ganancia del regulador y con el PSS."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, MUTE, YEL, Tone
from figures.svg import Canvas

# Autovalores del capítulo (parte real en 1/s, imaginaria en rad/s).
AVR = [(0, -0.141, 6.710), (50, -0.047, 6.664), (100, 0.048, 6.689), (200, 0.115, 6.797)]
# Dónde va el rótulo de cada punto: (desplazamiento en x, en y, anclaje).
LABELS = {0: (0.0, 0.07, "middle"), 50: (0.0, -0.08, "middle"), 100: (0.03, -0.06, "start"),
          200: (0.03, 0.05, "start")}
PSS = (-1.389, 6.593)
ZETA = 0.05


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 270, (-1.6, 0.4), (6.0, 7.0))
    unstable = Tone(BLUE_BG, BLUE_BG)
    c.rect(ax.x(0), ax.top, ax.right - ax.x(0), ax.height, tone=unstable, radius=0, width=0)
    ax.frame(c, ticks([-1.6, -1.2, -0.8, -0.4, 0.0, 0.4], 1),
             ticks([6.0, 6.25, 6.5, 6.75, 7.0], 2), "parte real (1/s)",
             "parte imaginaria (rad/s)")
    c.line([ax.px(0, 6.0), ax.px(0, 7.0)], color=MUTE)
    ax.note(c, 0.05, 6.95, "inestable", color=MUTE)
    slope = math.sqrt(1 - ZETA**2) / ZETA          # recta de amortiguamiento constante
    c.line([ax.px(-6.0 / slope, 6.0), ax.px(-7.0 / slope, 7.0)], color=MUTE, dashed=True)
    ax.note(c, -0.33, 6.05, "ζ = 5 %", color=MUTE, anchor="end")
    c.line([ax.px(re, im) for _, re, im in AVR], color=BLUE)
    for ka, re, im in AVR:
        c.circle(*ax.px(re, im), 4.5, fill=BLUE)
        dx, dy, anchor = LABELS[ka]
        ax.note(c, re + dx, im + dy, f"KA = {ka}", color=BLUE, anchor=anchor)
    c.circle(*ax.px(*PSS), 5, fill=YEL)
    ax.label(c, PSS[0] + 0.02, PSS[1] - 0.1, "KA = 200 con PSS", YEL)
    return c.render()

