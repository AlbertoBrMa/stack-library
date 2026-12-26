"""Capítulo 9: los números de una respuesta al escalón (ζ = 0,5, ωn = 1 rad/s)."""

import math

from figures.plot_axes import Plot, ticks
from figures.sig_laplace import second_order_step
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

ZETA, WN = 0.5, 1.0
BAND = 0.02


def y(t: float) -> float:
    return second_order_step(ZETA, WN, t)


def crossing(level: float) -> float:
    lo, hi = 0.0, 3.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if y(mid) < level else (lo, mid)
    return lo


def settling() -> float:
    ts = [k * 0.01 for k in range(2001)]
    return max(t for t in ts if abs(y(t) - 1) > BAND)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(70, 40, 520, 270, (0, 12), (0, 1.3))
    y_ticks = ticks([0, 0.5, 1], 1)
    ax.frame(c, ticks(range(0, 13, 2), unit="s"), y_ticks, "tiempo", "salida")
    for level in (0.98, 1.02):
        ax.curve(c, [(0, level), (12, level)], color=YEL, dashed=True, width=1)
    for level, text in ((0.1, "10 %"), (0.9, "90 %")):
        ax.curve(c, [(0, level), (12, level)], color=MUTE, dashed=True, width=1)
        ax.note(c, 11.9, level + 0.04, text, color=MUTE, anchor="end")
    ax.function(c, y, color=BLUE)
    t10, t90 = crossing(0.1), crossing(0.9)
    tp = math.pi / (WN * math.sqrt(1 - ZETA**2))
    ts = settling()
    for t, v in ((t10, 0.1), (t90, 0.9)):
        ax.curve(c, [(t, 0), (t, v)], color=MUTE, dashed=True, width=1)
    c.arrow([ax.px(t10, 0.05), ax.px(t90, 0.05)], color=INK, start=True)
    ax.note(c, (t10 + t90) / 2, 0.12, "subida tr", color=INK, anchor="middle")
    ax.curve(c, [(tp, 0), (tp, y(tp))], color=MUTE, dashed=True, width=1)
    c.arrow([ax.px(tp + 0.4, 1.0), ax.px(tp + 0.4, y(tp))], color=INK, start=True)
    ax.note(c, tp + 0.6, 1.1, "sobreoscilación Mp = 16 %", color=INK)
    ax.note(c, tp, 0.6, "tp", color=INK, anchor="middle")
    ax.curve(c, [(ts, 0), (ts, 0.98)], color=YEL, dashed=True, width=1)
    ax.note(c, ts + 0.2, 0.75, "establecimiento ts", color=YEL)
    ax.note(c, 11.9, 1.06, "banda de \N{PLUS-MINUS SIGN}2 %", color=YEL, anchor="end")
    return c.render()
