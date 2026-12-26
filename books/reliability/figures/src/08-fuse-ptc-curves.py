"""Capítulo 8: tiempo de apertura de un fusible rápido de 1 A y de disparo de un PTC de 0,5 A."""

import math

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, YEL
from figures.svg import Canvas

FUSE_I2T = 1.07          # A²s, fusión nominal del 217 de 1 A
PTC_IC = math.sqrt(0.5 * 1.0)   # A, entre I_hold e I_trip
PTC_TAU = 4.0 / math.log(2.5**2 / (2.5**2 - PTC_IC**2))  # s, para pasar por 4,0 s a 2,5 A

# (corriente, mínimo, máximo) de la tabla de apertura de la serie 217 para 1 A
BANDS = [(2.75, 0.05, 2.0), (4.0, 0.01, 0.3), (10.0, 0.0011, 0.02)]

AMPS = [(0.5, "0,5 A"), (1.0, "1 A"), (2.0, "2 A"), (5.0, "5 A"), (10.0, "10 A"), (50.0, "50 A")]
SECONDS = [
    (1e-3, "1 ms"), (1e-2, "10 ms"), (0.1, "0,1 s"), (1.0, "1 s"), (10.0, "10 s"),
    (100.0, "100 s"), (1000.0, "1000 s"), (1e4, "10⁴ s"),
]


def ptc_time(i: float) -> float:
    return PTC_TAU * math.log(i * i / (i * i - PTC_IC**2))


def draw() -> str:
    c = Canvas(640, 430)
    ax = Plot(90, 40, 510, 320, (0.5, 50), (1e-3, 1e4), x_log=True, y_log=True)
    ax.frame(c, AMPS, SECONDS, "corriente", "tiempo hasta abrir o dispararse", x_grid=True)
    for amps, lo, hi in BANDS:
        x = ax.x(amps)
        c.line([(x, ax.y(lo)), (x, ax.y(hi))], color=BLUE, width=6)
    x15, x21 = ax.x(1.5), ax.x(2.1)
    c.arrow([(x15, ax.y(3600)), (x15, ax.y(1e4) + 2)], color=BLUE)
    c.line([(x21 - 6, ax.y(1800)), (x21 + 6, ax.y(1800))], color=BLUE, width=3)
    c.arrow([(x21, ax.y(1800)), (x21, ax.y(60))], color=BLUE)
    adiabatic = logspace(2.75, math.sqrt(FUSE_I2T / 1e-3), 60)
    ax.function(c, lambda i: FUSE_I2T / i**2, adiabatic, color=BLUE, dashed=True)
    ax.function(c, ptc_time, logspace(PTC_IC * 1.0005, 50, 200), color=YEL)
    c.circle(*ax.px(2.5, 4.0), 5, fill=YEL)
    ax.label(c, 1.55, 6000, "1,5 A: no abre en 1 h", BLUE)
    ax.label(c, 2.15, 1500, "2,1 A: abre antes de 30 min", BLUE)
    ax.label(c, 10.5, 0.03, "bandas de la hoja", BLUE)
    ax.label(c, 12, 0.003, "I²t = 1,07 A²s", BLUE)
    ax.label(c, 2.6, 6.5, "PTC: 4,0 s máx. a 2,5 A", YEL)
    ax.label(c, 0.75, 0.15, "modelo del PTC", YEL)
    return c.render()
