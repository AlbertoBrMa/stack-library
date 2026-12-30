"""Capítulo 24: la unión del LM1117 en el tiempo, simulación 2D frente al modelo de un nudo."""

from typing import Final

from figures.ode_pde_board_model import (
    AMBIENT,
    ONE_TAU,
    POWER,
    build,
    crossing,
    lumped,
    theta_ja,
    transient,
)
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
T_END: Final = 1200.0                # s
PLOT: Final = Plot(56.0, 28.0, 380.0, 240.0, (0.0, T_END), (AMBIENT, 45.0))
LUMPED_STEPS: Final = 240
DOT_R: Final = 3.5
LABEL_DX: Final = 10.0               # s
LABEL_DY: Final = 1.2                # °C


def _mark(c: Canvas, t: float, value: float, color: str, below: bool) -> None:
    c.circle(*PLOT.px(t, value), DOT_R, fill=color)
    dy = -LABEL_DY if below else LABEL_DY
    PLOT.label(c, t + LABEL_DX, value + dy, f"63 % a los {decimal(t, 0)} s", color=color)


def draw() -> str:
    board = build()
    final = POWER * theta_ja(board)
    curve = [(t, steady(v)) for t, v in transient(board, T_END) if t <= T_END]
    simple = [(t, steady(lumped(t))) for t in spaced(0.0, T_END, LUMPED_STEPS)]
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 1201, 200)), ticks(range(25, 46, 5)), "t (s)",
               "temperatura de la unión (°C)")
    PLOT.curve(c, [(0.0, AMBIENT + final), (T_END, AMBIENT + final)], color=MUTE, dashed=True)
    PLOT.curve(c, [(t, AMBIENT + v) for t, v in simple], color=YEL, dashed=True)
    PLOT.curve(c, [(t, AMBIENT + v) for t, v in curve], color=BLUE)
    level = ONE_TAU * final
    _mark(c, steady(crossing(curve, level)), AMBIENT + level, BLUE, below=False)
    _mark(c, steady(crossing(simple, level)), AMBIENT + level, YEL, below=True)
    PLOT.label(c, T_END * 0.55, AMBIENT + final - 2.2, "simulación 2D", color=BLUE)
    PLOT.label(c, T_END * 0.55, AMBIENT + final - 4.0, "un nudo (RC)", color=YEL)
    return c.render()
