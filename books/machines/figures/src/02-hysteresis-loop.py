"""Capítulo 2: forma típica de un ciclo de histéresis, con remanencia y campo coercitivo."""

import math

from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

HC, HS, BS = 0.25, 0.45, 1.0      # unidades arbitrarias


def branch(h: float, up: bool) -> float:
    shift = HC if up else -HC
    return BS * math.tanh((h - shift) / HS)


def draw() -> str:
    c = Canvas(560, 380)
    ax = Plot(60, 30, 440, 300, (-2.0, 2.0), (-1.15, 1.15))
    hs = [-2 + 4 * k / 200 for k in range(201)]
    ax.curve(c, [(h, branch(h, True)) for h in hs], color=BLUE)
    ax.curve(c, [(h, branch(h, False)) for h in hs], color=BLUE)
    first = [(h, (branch(h, True) + branch(h, False)) / 2) for h in hs[100:]]
    ax.curve(c, first, color=MUTE, dashed=True)
    c.line([ax.px(-2, 0), ax.px(2, 0)], color=INK, width=THIN)
    c.line([ax.px(0, -1.15), ax.px(0, 1.15)], color=INK, width=THIN)
    c.text(ax.right + 6, ax.y(0), "H", TextStyle(anchor="start"))
    c.text(ax.x(0) + 8, ax.top, "B", TextStyle(anchor="start"))
    br = branch(0, False)
    c.circle(*ax.px(0, br), 4, fill=YEL)
    c.circle(*ax.px(HC, 0), 4, fill=YEL)
    c.circle(*ax.px(-HC, 0), 4, fill=YEL)
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
    c.text(ax.x(0) - 10, ax.y(br), "remanencia Br", TextStyle(anchor="end", size=SMALL_SIZE))
    c.text(ax.x(HC) + 8, ax.y(0) + 16, "Hc", small)
    left = TextStyle(anchor="end", size=SMALL_SIZE)
    c.text(ax.x(-HC) - 8, ax.y(0) - 16, "\N{MINUS SIGN}Hc", left)
    c.text(ax.x(1.1), ax.y(1.05), "saturación", small)
    c.text(ax.x(0.75), ax.y(0.3), "primera imanación", TextStyle(anchor="start",
                                                                 size=SMALL_SIZE, color=MUTE))
    c.text(280, 365, "área del ciclo: energía perdida por ciclo y por m³",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
