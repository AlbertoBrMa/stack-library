"""Capítulo 10: la microstrip de referencia resuelta en la rejilla graduada del proyecto."""

from figures.em_fields import Grid
from figures.em_laplace import equipotentials, ground_plane
from figures.em_model_laplace_net import STRIP_H, STRIP_W, microstrip
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, WARM
from figures.svg import Canvas, TextStyle

MM = 1e-3
FINE = STRIP_H / 20
GROWTH = 1.15
BOX = 20 * STRIP_H
SOR_SWEEPS = 670            # las que pide hoy la tolerancia por defecto (1e-6), fijas
HALF_WINDOW = 6 * MM
TOP = 6 * MM
PLOT = Plot(30, 20, 500, 250, (-HALF_WINDOW, HALF_WINDOW), (0.0, TOP))
LEVELS = tuple(k / 10 for k in range(1, 10))
CONTOUR_GRID = Grid(-HALF_WINDOW, HALF_WINDOW, 0.0, TOP, 241, 121)
STRIP_WIDTH = 4.0
GRID_WIDTH = 0.25


def mesh(c: Canvas, xs: tuple[float, ...], ys: tuple[float, ...]) -> None:
    for x in xs:
        if abs(x) <= HALF_WINDOW:
            c.line([PLOT.px(x, 0), PLOT.px(x, TOP)], color=MUTE, width=GRID_WIDTH)
    for y in ys:
        if y <= TOP:
            c.line([PLOT.px(-HALF_WINDOW, y), PLOT.px(HALF_WINDOW, y)], color=MUTE,
                   width=GRID_WIDTH)


def board(c: Canvas) -> None:
    left, top = PLOT.px(-HALF_WINDOW, STRIP_H)
    c.rect(left, top, PLOT.width, PLOT.bottom - top, tone=WARM, radius=0, width=0)


def labels(c: Canvas) -> None:
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    PLOT.label(c, -HALF_WINDOW + 0.2 * MM, STRIP_H / 2, "FR-4, εr 4,5, 1,53 mm", color=MUTE)
    c.text(PLOT.left + 6, PLOT.top + 12, "aire", small)
    PLOT.label(c, -1.4 * MM, STRIP_H + 0.45 * MM, "pista de 2,84 mm a 1 V", color=BLUE)
    c.text(PLOT.right, PLOT.bottom + 22, "plano de masa a 0 V",
           TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(560, 320)
    sol = microstrip(FINE, GROWTH, BOX, SOR_SWEEPS)
    board(c)
    mesh(c, sol.xs, sol.ys)
    equipotentials(c, PLOT, sol.at, CONTOUR_GRID, LEVELS, color=INK)
    c.line([PLOT.px(-STRIP_W / 2, STRIP_H), PLOT.px(STRIP_W / 2, STRIP_H)], color=BLUE,
           width=STRIP_WIDTH)
    ground_plane(c, PLOT.left, PLOT.right, PLOT.bottom)
    c.line([(PLOT.left, PLOT.top), (PLOT.right, PLOT.top)], color=MUTE, width=THIN, dashed=True)
    labels(c)
    return c.render()
