"""Capítulo 12: la integración por partes como suma de dos áreas."""

from typing import Final

from figures.calc_common import shade_under
from figures.plot_axes import Plot, spaced
from figures.style import BG, BLUE, BLUE_BG, INK, MUTE, THIN, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

V_A: Final = 0.8
V_B: Final = 3.2
U_OFFSET: Final = 0.7
U_GAIN: Final = 0.45
U_CURVE: Final = 0.08
STEPS: Final = 200
AXIS_TEXT: Final = TextStyle(size=12, color=MUTE)


def u_of(v: float) -> float:
    return U_OFFSET + U_GAIN * v + U_CURVE * v * v


def v_of(u: float) -> float:
    lo, hi = 0.0, 10.0
    for _ in range(STEPS):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if u_of(mid) < u else (lo, mid)
    return (lo + hi) / 2


def axes(c: Canvas, ax: Plot) -> None:
    c.arrow([ax.px(0.0, 0.0), ax.px(4.0, 0.0)], color=INK, width=THIN)
    c.arrow([ax.px(0.0, 0.0), ax.px(0.0, 3.4)], color=INK, width=THIN)
    c.text(ax.x(4.0), ax.y(0.0) + 16, "v", AXIS_TEXT)
    c.text(ax.x(0.0) - 12, ax.y(3.4), "u", AXIS_TEXT)
    for v, text in ((V_A, "v(a)"), (V_B, "v(b)")):
        c.text(ax.x(v), ax.y(0.0) + 16, text, AXIS_TEXT)
    for u, text in ((u_of(V_A), "u(a)"), (u_of(V_B), "u(b)")):
        c.text(ax.x(0.0) - 8, ax.y(u), text, TextStyle(size=12, color=MUTE, anchor="end"))


def draw() -> str:
    c = Canvas(560, 360)
    ax = Plot(80, 20, 440, 300, (0.0, 4.0), (0.0, 3.4))
    ua, ub = u_of(V_A), u_of(V_B)
    shade_under(ax, c, u_of, (V_A, V_B), fill=BLUE_BG)
    us = spaced(ua, ub, STEPS)
    c.polygon([ax.px(v_of(u), u) for u in us] + [ax.px(0.0, ub), ax.px(0.0, ua)], fill=YEL_BG)
    c.polygon([ax.px(0, 0), ax.px(V_A, 0), ax.px(V_A, ua), ax.px(0, ua)], fill=BG, stroke=MUTE)
    c.line([ax.px(0, ub), ax.px(V_B, ub), ax.px(V_B, 0)], color=MUTE, width=THIN, dashed=True)
    ax.function(c, u_of, spaced(V_A, V_B, STEPS), color=INK)
    axes(c, ax)
    ax.note(c, 2.1, 0.7, "∫ u dv", color=BLUE, anchor="middle")
    ax.note(c, 0.75, (ua + ub) / 2 + 0.15, "∫ v du", color=YEL, anchor="middle")
    ax.note(c, V_A / 2, ua / 2, "u(a)·v(a)", color=MUTE, anchor="middle")
    return c.render()
