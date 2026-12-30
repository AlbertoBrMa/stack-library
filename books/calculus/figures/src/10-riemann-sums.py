"""Capítulo 10: la carga del RC de referencia como suma de rectángulos por la izquierda."""

from typing import Final

from figures.calc_integ import pieces
from figures.calc_model_rc import rc_current_ma
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

WIDTH: Final = 600.0
PANEL_H: Final = 250.0
T_END: Final = 2.0
COUNTS: Final = (6, 24)
T_TICKS: Final = (0.0, 0.5, 1.0, 1.5, 2.0)
I_TICKS: Final = (0.0, 0.25, 0.5)


def panel(c: Canvas, top: float, n: int) -> None:
    ax = Plot(80, top + 30, 480, 160, (0.0, T_END), (0.0, 0.55))
    ax.frame(c, ticks(T_TICKS, unit="s"), ticks(I_TICKS), "t", "i (mA)")
    pieces(c, ax, rc_current_ma, 0.0, T_END, n, "left")
    ax.function(c, rc_current_ma, color=INK)
    ax.label(c, 0.9, 0.45, f"{n} trozos por la izquierda", BLUE)
    ax.note(c, 0.9, 0.36, "la altura de cada uno es i al principio del trozo", color=MUTE)


def draw() -> str:
    c = Canvas(WIDTH, 2 * PANEL_H)
    for row, n in enumerate(COUNTS):
        panel(c, row * PANEL_H, n)
    return c.render()
