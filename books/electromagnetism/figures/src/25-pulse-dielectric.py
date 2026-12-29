"""Capítulo 25: un pulso gaussiano se parte en la superficie entre el vacío y un εr = 4."""

from figures.em_model_radiation_fdtd import gaussian, run_1d
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, MUTE
from figures.svg import Canvas

CELLS, INTERFACE, EPS_R = 1000, 500, 4.0
SOURCE_CELL, T0, WIDTH = 250, 160, 40       # los de `coeficientes` en el capítulo
SNAPSHOTS = (500, 660, 1200)
PANEL_H, GAP, TOP, LEFT, PLOT_W = 110, 46, 34, 80, 520
Y_RANGE = (-0.5, 1.15)
LABEL_Y = 0.85
Y_TICKS = [(-1 / 3, "\N{MINUS SIGN}1/3"), (0.0, "0"), (2 / 3, "2/3"), (1.0, "1")]


def shade(c: Canvas, p: Plot) -> None:
    lo, hi = Y_RANGE
    corners = [p.px(INTERFACE, lo), p.px(CELLS, lo), p.px(CELLS, hi), p.px(INTERFACE, hi)]
    c.polygon(corners, fill=BLUE_BG, opacity=0.8)


def panel(c: Canvas, top: float, step: int, field: list[float], last: bool) -> None:
    p = Plot(LEFT, top, PLOT_W, PANEL_H, (0, CELLS), Y_RANGE)
    shade(c, p)
    x_ticks = ticks(range(0, CELLS + 1, 250)) if last else []
    p.frame(c, x_ticks, Y_TICKS, "celda" if last else "", "Ez",
            y_label_at=(-40, -12))
    p.curve(c, list(enumerate(field)), color=BLUE)
    p.note(c, CELLS - 20, LABEL_Y, f"paso {step}", color=MUTE, anchor="end")
    p.note(c, INTERFACE + 20, LABEL_Y, "εr = 4", color=MUTE)


def draw() -> str:
    eps = [1.0] * INTERFACE + [EPS_R] * (CELLS - INTERFACE)
    pulse = gaussian(T0, WIDTH)
    shots = run_1d(eps, max(SNAPSHOTS) + 1, lambda n: [(SOURCE_CELL, pulse(n))],
                   snapshots=SNAPSHOTS)
    c = Canvas(640, TOP + 3 * PANEL_H + 2 * GAP + 60)
    for k, step in enumerate(SNAPSHOTS):
        panel(c, TOP + k * (PANEL_H + GAP), step, shots[step], k == len(SNAPSHOTS) - 1)
    return c.render()
