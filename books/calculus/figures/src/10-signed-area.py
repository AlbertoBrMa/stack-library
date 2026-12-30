"""Capítulo 10: área con signo de un periodo de la senoidal de la red."""

import math
from typing import Final

from figures.calc_common import shade_under
from figures.calc_func_model import MAINS_HZ, MAINS_PEAK_V, mains
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL, YEL_BG
from figures.svg import Canvas

MS: Final = 1e-3
PEAK: Final = MAINS_PEAK_V
PERIOD_MS: Final = 1 / MAINS_HZ / MS
HALF_MS: Final = PERIOD_MS / 2
HALF_AREA: Final = 2 * PEAK / (2 * math.pi * MAINS_HZ)   # V·s


def mains_ms(t_ms: float) -> float:
    return mains(t_ms * MS)


def area_text(sign: str) -> str:
    return f"{sign}{HALF_AREA:.3f} V·s".replace(".", ",")


def draw() -> str:
    c = Canvas(600, 320)
    ax = Plot(80, 40, 480, 220, (0.0, PERIOD_MS), (-PEAK * 1.15, PEAK * 1.15))
    ax.frame(c, ticks((0, 5, 10, 15, 20), unit="ms"), ticks((-PEAK, 0, PEAK), unit="V"),
             "t", "v(t)")
    shade_under(ax, c, mains_ms, (0.0, HALF_MS), fill=BLUE_BG)
    shade_under(ax, c, mains_ms, (HALF_MS, PERIOD_MS), fill=YEL_BG)
    ax.function(c, mains_ms, color=INK)
    ax.note(c, 5.0, 140.0, area_text("+"), color=BLUE, anchor="middle")
    ax.note(c, 15.0, -140.0, area_text("\N{MINUS SIGN}"), color=YEL, anchor="middle")
    ax.label(c, 10.6, 260.0, "periodo completo: 0", MUTE)
    return c.render()
