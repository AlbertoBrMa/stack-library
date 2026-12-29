"""Capítulo 2: la derivada como pendiente de la tangente y la integral como suma de rectángulos."""

import math
from typing import Final

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
PANEL_H: Final = 270.0
Q_MC: Final = 0.5                  # carga final, mC (100 uF a 5 V)
TAU: Final = 0.1                   # s (1 kΩ por 100 uF)
I0_MA: Final = 5.0                 # corriente inicial, mA (5 V entre 1 kΩ)
T0: Final = 0.1                    # instante donde se mira la pendiente
SECANT_H: Final = (0.1, 0.05)
T_MAX: Final = 0.4
RECTANGLES: Final = 10
T_INT: Final = 0.1                 # se integra de 0 a este instante


def q(t: float) -> float:
    return Q_MC * (1 - math.exp(-t / TAU))


def i(t: float) -> float:
    return I0_MA * math.exp(-t / TAU)


def derivative_panel(c: Canvas) -> None:
    ax = Plot(80, 30, 480, 180, (0.0, T_MAX), (0.0, 0.6))
    ax.frame(c, ticks((0.0, 0.1, 0.2, 0.3, 0.4), unit="s"), ticks((0.0, 0.25, 0.5)),
             "t", "q (mC)")
    ax.function(c, q, color=INK)
    slope = i(T0)
    span = 0.09
    ax.curve(c, [(T0 - span, q(T0) - slope * span), (T0 + span, q(T0) + slope * span)],
             color=BLUE)
    for h in SECANT_H:
        ax.curve(c, [(T0, q(T0)), (T0 + h, q(T0 + h))], color=YEL, dashed=True)
        c.circle(*ax.px(T0 + h, q(T0 + h)), 3, fill=YEL)
    c.circle(*ax.px(T0, q(T0)), 3.5, fill=BLUE)
    ax.label(c, 0.215, 0.53, "tangente: pendiente = dq/dt", BLUE)
    ax.label(c, 0.21, 0.36, "secantes con h = 0,1 y 0,05 s", YEL)


def integral_panel(c: Canvas, top: float) -> None:
    ax = Plot(80, top + 30, 480, 180, (0.0, T_MAX), (0.0, 6.0))
    ax.frame(c, ticks((0.0, 0.1, 0.2, 0.3, 0.4), unit="s"), ticks((0.0, 2.5, 5.0)),
             "t", "i (mA)")
    width = T_INT / RECTANGLES
    for k in range(RECTANGLES):
        left = k * width
        height = i(left + width / 2)
        corners = [ax.px(left, 0), ax.px(left, height), ax.px(left + width, height),
                   ax.px(left + width, 0)]
        c.polygon(corners, fill=BLUE_BG, stroke=BLUE)
    ax.function(c, i, color=INK)
    ax.label(c, 0.13, 3.6, "área = carga que entra entre 0 y 0,1 s", BLUE)
    ax.note(c, 0.13, 2.3, "Δt = 0,01 s; altura: i en el centro", color=MUTE)


def draw() -> str:
    c = Canvas(WIDTH, 2 * PANEL_H)
    derivative_panel(c)
    integral_panel(c, PANEL_H)
    return c.render()
