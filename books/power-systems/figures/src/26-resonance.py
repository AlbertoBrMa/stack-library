"""Capítulo 26: impedancia armónica en B0, sin batería, con batería y con ella desintonizada."""

import math

from figures.plot_axes import Plot, decades, logspace, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

R_NET = 20**2 / 3000 * 0.1 / math.sqrt(1.01) + 0.004 * 20**2 / 40
X_NET = 20**2 / 3000 / math.sqrt(1.01) + math.sqrt(0.12**2 - 0.004**2) * 20**2 / 40
R_LOAD = 20**2 / 2.4
XC = 20**2 / 4                      # 4 Mvar a 20 kV
DETUNE = 0.07
R_REACTOR = 0.14
ORDERS = logspace(1.0, 20.0, 600)


def z_b0(h: float, bank: str) -> float:
    y = 1 / complex(R_NET, h * X_NET) + 1 / R_LOAD
    if bank == "plain":
        y += 1 / complex(0, -XC / h)
    elif bank == "detuned":
        y += 1 / complex(R_REACTOR, DETUNE * XC * h - XC / h)
    return abs(1 / y)


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(90, 40, 500, 300, (1.0, 20.0), (0.5, 300.0), x_log=True, y_log=True)
    ax.frame(c, ticks([1.0, 2.0, 3.0, 5.0, 7.0, 11.0, 13.0, 20.0], 0),
             [*decades(1.0, 100.0, " \N{OHM SIGN}"), (300.0, "300 \N{OHM SIGN}")],
             "orden del armónico (\N{MULTIPLICATION SIGN} 50 Hz)",
             "impedancia vista desde B0 (por fase)")
    for h in (5.0, 7.0, 11.0, 13.0):
        c.line([ax.px(h, 0.5), ax.px(h, 300.0)], color=MUTE, dashed=True)
    ax.function(c, lambda h: z_b0(h, "none"), ORDERS, color=INK)
    ax.function(c, lambda h: z_b0(h, "plain"), ORDERS, color=YEL)
    ax.function(c, lambda h: z_b0(h, "detuned"), ORDERS, color=BLUE)
    ax.label(c, 1.05, 3.0, "sin batería", INK)
    ax.label(c, 9.2, 150.0, "con 4 Mvar: pico en h = 8,67", YEL)
    ax.label(c, 3.9, 0.75, "desintonizada al 7 %: mínimo en h = 3,78", BLUE)
    return c.render()
