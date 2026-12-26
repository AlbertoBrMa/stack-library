"""Capítulo 9: la región del plano s que cumple Mp ≤ 5 % y ts ≤ 1 s."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_laplace import draw_pz, s_axes
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

ZETA_MIN = 0.6901
SIGMA_MAX = -4.0


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(70, 40, 520, 300, (-12, 2), (-8, 8))
    slope = math.tan(math.acos(ZETA_MIN))
    x0, edge = ax.x_range[0], -8 / slope
    corner = -SIGMA_MAX * slope
    region = [ax.px(SIGMA_MAX, corner), ax.px(edge, 8), ax.px(x0, 8), ax.px(x0, -8),
              ax.px(edge, -8), ax.px(SIGMA_MAX, -corner)]
    c.polygon(region, fill=BLUE_BG)
    ax.frame(c, ticks(range(-12, 3, 2)), ticks(range(-8, 9, 4)), "parte real",
             "parte imaginaria", x_grid=True)
    s_axes(c, ax)
    ax.curve(c, [(0, 0), (edge, 8)], color=BLUE)
    ax.curve(c, [(0, 0), (edge, -8)], color=BLUE)
    ax.curve(c, [(SIGMA_MAX, -8), (SIGMA_MAX, 8)], color=YEL)
    draw_pz(c, ax, [complex(-5, 4), complex(-5, -4)], color=INK)
    draw_pz(c, ax, [complex(-2, 6), complex(-2, -6)], color=MUTE)
    ax.label(c, -11.6, 1.2, "cumple las dos", BLUE)
    ax.label(c, -1.2, 7.0, "\N{GREEK SMALL LETTER ZETA} = 0,69 (Mp = 5 %)", BLUE)
    ax.label(c, -3.8, -7.0, "\N{GREEK SMALL LETTER SIGMA} = \N{MINUS SIGN}4 (ts = 1 s)", YEL)
    ax.note(c, -4.7, 4.9, "\N{MINUS SIGN}5 \N{PLUS-MINUS SIGN} 4j", color=INK)
    ax.note(c, -1.7, 6.0, "\N{MINUS SIGN}2 \N{PLUS-MINUS SIGN} 6j", color=MUTE)
    return c.render()
