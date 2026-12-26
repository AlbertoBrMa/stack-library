"""Capítulo 21: Nyquist del PI de referencia con la planta térmica identificada."""

import cmath
import math

from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

MS = 1.65
LO, HI = -2.0, 1.0


def loop(w: float) -> complex:
    s = 1j * w
    return 2.0 * (1 + 1 / (120.0 * s)) * 5.0 * cmath.exp(-15.0 * s) / (300.0 * s + 1)


def circle(cx: float, r: float) -> list[tuple[float, float]]:
    return [(cx + r * math.cos(a / 60 * math.pi), r * math.sin(a / 60 * math.pi))
            for a in range(121)]


def draw() -> str:
    c = Canvas(560, 520)
    ax = Plot(80, 30, 420, 420, (-2, 1), (-2, 1))
    x_name = "parte real de L(j\N{GREEK SMALL LETTER OMEGA})"
    ax.frame(c, ticks((-2, -1, 0, 1)), ticks((-2, -1, 0, 1)), x_name, "parte imaginaria",
             x_grid=True)
    c.line([ax.px(0, -2), ax.px(0, 1)], color=MUTE, width=1.0)
    c.line([ax.px(-2, 0), ax.px(1, 0)], color=MUTE, width=1.0)
    ax.curve(c, circle(0, 1), color=MUTE, dashed=True)
    ax.curve(c, circle(-1, 1 / MS), color=YEL, dashed=True)
    pts = [loop(w) for w in logspace(0.004, 1.0, 1500)]
    inside = [(p.real, p.imag) for p in pts if LO <= p.real <= HI and p.imag >= LO]
    ax.curve(c, inside, color=BLUE)
    c.circle(*ax.px(-1, 0), 4, fill=INK)
    ax.label(c, -1.15, 0.12, "\N{MINUS SIGN}1", INK)
    pm = math.radians(-127.5)
    c.line([ax.px(0, 0), ax.px(math.cos(pm), math.sin(pm))], color=INK, width=1.0)
    c.circle(*ax.px(math.cos(pm), math.sin(pm)), 4, fill=BLUE)
    c.circle(*ax.px(-0.331, 0), 4, fill=BLUE)
    ax.label(c, -0.45, -1.05, "cruce: MF = 52,5°", INK)
    ax.label(c, -0.6, 0.45, "corte en \N{MINUS SIGN}0,33: MG = 9,6 dB", INK)
    ax.label(c, -1.95, -0.75, "círculo 1/Ms", YEL)
    ax.label(c, 0.05, -1.7, "L(j\N{GREEK SMALL LETTER OMEGA})", BLUE)
    return c.render()
