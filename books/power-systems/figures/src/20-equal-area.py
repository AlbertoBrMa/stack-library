"""Capítulo 20: el criterio de las áreas iguales en el ángulo crítico de despeje."""

import math
from collections.abc import Callable

from figures.grid_stability import marker, shade_between
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL, YEL_BG
from figures.svg import Canvas

P = 0.8
P_PRE, P_FAL, P_POS = 1.524, 0.577, 1.123
D0 = math.degrees(math.asin(P / P_PRE))
DMAX = 180 - math.degrees(math.asin(P / P_POS))


def _critical() -> float:
    d0, dm = math.radians(D0), math.radians(DMAX)
    c = (P * (dm - d0) + P_POS * math.cos(dm) - P_FAL * math.cos(d0)) / (P_POS - P_FAL)
    return math.degrees(math.acos(c))


def _sine(pmax: float) -> Callable[[float], float]:
    return lambda d: pmax * math.sin(math.radians(d))


def _flat(_: float) -> float:
    return P


def draw() -> str:
    dc = _critical()
    c = Canvas(640, 400)
    ax = Plot(70, 40, 530, 290, (0, 180), (0, 1.7))
    pre, fal, pos = (_sine(k) for k in (P_PRE, P_FAL, P_POS))
    shade_between(c, ax, _flat, fal, D0, dc, fill=BLUE_BG)
    shade_between(c, ax, pos, _flat, dc, DMAX, fill=YEL_BG)
    ax.frame(c, [(v, f"{v}°") for v in range(0, 181, 30)], ticks([0, 0.4, 0.8, 1.2, 1.6], 1),
             "ángulo de carga δ", "potencia (p.u.)")
    ax.function(c, pre, color=MUTE, dashed=True)
    ax.function(c, fal, color=BLUE)
    ax.function(c, pos, color=INK)
    ax.curve(c, [(0, P), (180, P)], color=YEL)
    for x, text in ((D0, "δ0"), (dc, "δc"), (DMAX, "δmax")):
        marker(c, ax, x, text)
    ax.label(c, 92, 1.56, "antes de la falta", MUTE)
    ax.label(c, 138, 1.13, "después del despeje", INK)
    ax.label(c, 128, 0.17, "durante la falta", BLUE)
    ax.label(c, 150, 0.86, "Pm = 0,8", YEL)
    ax.note(c, 55, 0.62, "A1", color=BLUE, anchor="middle")
    ax.note(c, 100, 0.92, "A2", color=YEL, anchor="middle")
    return c.render()
