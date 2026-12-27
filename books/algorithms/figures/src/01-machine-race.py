"""Capítulo 1: segundos que tarda un algoritmo cuadrático en dos máquinas frente a uno n log n."""

import math
from collections.abc import Callable

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

SLOW = 1e9    # operaciones por segundo
FAST = 1e11
TOP = 1e5     # segundos: el techo de la gráfica
XS = logspace(1e3, 1e9, 200)
X_TICKS = [(1e3, "10³"), (1e4, "10⁴"), (1e5, "10⁵"), (1e6, "10⁶"), (1e7, "10⁷"), (1e8, "10⁸"),
           (1e9, "10⁹")]
Y_TICKS = [(1e-6, "1 \N{MICRO SIGN}s"), (1e-3, "1 ms"), (1.0, "1 s"), (60.0, "1 min"),
           (3600.0, "1 h"),
           (86400.0, "1 día")]
LEGEND = TextStyle(size=SMALL_SIZE, anchor="start")


def visible(ax: Plot, c: Canvas, f: Callable[[float], float], color: str) -> None:
    """La curva hasta donde cabe bajo el techo (sin el tramo recortado)."""
    ax.curve(c, [(n, f(n)) for n in XS if f(n) <= TOP], color=color)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 290, (1e3, 1e9), (1e-6, TOP), x_log=True, y_log=True)
    ax.frame(c, X_TICKS, Y_TICKS, "tamaño de la entrada, n", "tiempo", x_grid=True)
    curves = [
        (lambda n: n * n / SLOW, YEL, "n², máquina lenta", 31_622, "31.622"),
        (lambda n: n * n / FAST, INK, "n², máquina 100 veces más rápida", 316_227, "316.227"),
        (lambda n: n * math.log2(n) / SLOW, BLUE, "n log₂ n, máquina lenta", 39_620_077,
         "39,6 millones"),
    ]
    lx, ly = ax.x(1.3e6), ax.y(3e-4)
    for k, (f, color, name, n, text) in enumerate(curves):
        visible(ax, c, f, color)
        ax.curve(c, [(n, 1e-6), (n, 1.0)], color=color, dashed=True, width=1.0)
        c.circle(*ax.px(n, 1.0), 3.5, fill=color)
        ax.note(c, n * 1.15, 0.3, text, color=color)
        y = ly + k * 20
        c.backdrop(lx - 6, y - 10, 270, 20, radius=3)
        c.line([(lx, y), (lx + 24, y)], color=color, width=2.5)
        c.text(lx + 32, y, name, LEGEND)
    ax.note(c, 1.2e3, 2.2, "presupuesto", color=MUTE)
    return c.render()
