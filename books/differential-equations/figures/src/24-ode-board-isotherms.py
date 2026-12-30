"""Capítulo 24: isotermas de la placa con 1 in² de cobre y 0,28 W en el SOT-223."""

from typing import Final

from figures.em_fields import Grid, contour, draw_contour
from figures.ode_pde_board_model import (
    BOARD_CELLS,
    CELL,
    COPPER_CELLS,
    POWER,
    TAB_CELLS,
    build,
    steady_state,
)
from figures.ode_pde_plot import MM
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, INK, SMALL_SIZE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
HEIGHT: Final = 380.0
HALF_MM: Final = BOARD_CELLS * CELL / MM / 2
PLOT: Final = Plot(70.0, 28.0, 300.0, 300.0, (-HALF_MM, HALF_MM), (-HALF_MM, HALF_MM))
LEVELS_RIGHT: Final = (1.0, 4.0, 12.0)    # K
LEVELS_LEFT: Final = (2.0, 8.0, 14.0)     # K
TICKS: Final = (-30, -20, -10, 0, 10, 20, 30)
LEGEND_X: Final = 392.0
LEGEND_Y: Final = 60.0
LEGEND_GAP: Final = 24.0
SWATCH: Final = 14.0
LABEL_W: Final = 18.0
LABEL_H: Final = 16.0
START: Final = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
MIDDLE: Final = TextStyle(anchor="middle", size=SMALL_SIZE, color=INK)


def _centre_mm(index: int) -> float:
    return (index - (BOARD_CELLS - 1) / 2) * CELL / MM


def _square(c: Canvas, cols: int, rows: int, fill: str, stroke: str) -> None:
    hx, hy = cols * CELL / MM / 2, rows * CELL / MM / 2
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    c.polygon([PLOT.px(x, y) for x, y in corners], fill=fill, stroke=stroke)


def _crossing_mm(row: list[float], level: float, step: int) -> float:
    """Posición (mm) donde la fila central baja a `level`, yendo del centro hacia un lado."""
    k = (BOARD_CELLS - 1) // 2
    while 0 < k < BOARD_CELLS - 1 and row[k + step] > level:
        k += step
    frac = (row[k] - level) / (row[k] - row[k + step])
    return _centre_mm(k) + step * frac * CELL / MM


def _legend(c: Canvas) -> None:
    items = ((YEL_BG, YEL, "cobre de 1 in²"), (BLUE_BG, BLUE, "lengüeta"))
    for k, (fill, stroke, text) in enumerate(items):
        y = LEGEND_Y + k * LEGEND_GAP
        c.polygon([(LEGEND_X, y - SWATCH / 2), (LEGEND_X + SWATCH, y - SWATCH / 2),
                   (LEGEND_X + SWATCH, y + SWATCH / 2), (LEGEND_X, y + SWATCH / 2)],
                  fill=fill, stroke=stroke)
        c.text(LEGEND_X + SWATCH + 8, y, text, START)
    c.text(LEGEND_X, LEGEND_Y + 2 * LEGEND_GAP, "isotermas: K sobre el aire", START)
    c.text(LEGEND_X, LEGEND_Y + 3 * LEGEND_GAP, f"{decimal(POWER)} W en la lengüeta", START)


def draw() -> str:
    board = build()
    temps = [steady(t) for t in steady_state(board)]
    n = BOARD_CELLS
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(TICKS), ticks(TICKS), "x (mm)", "y (mm)")
    _square(c, BOARD_CELLS, BOARD_CELLS, "none", INK)
    _square(c, COPPER_CELLS, COPPER_CELLS, YEL_BG, YEL)
    _square(c, *TAB_CELLS, BLUE_BG, BLUE)
    grid = Grid(_centre_mm(0), _centre_mm(n - 1), _centre_mm(0), _centre_mm(n - 1), n, n)

    def field(x: float, y: float) -> float:
        j = round(x / (CELL / MM) + (n - 1) / 2)
        i = round(y / (CELL / MM) + (n - 1) / 2)
        return temps[i * n + j]

    row = temps[(n // 2) * n:(n // 2 + 1) * n]
    for levels, step in ((LEVELS_RIGHT, 1), (LEVELS_LEFT, -1)):
        for level in levels:
            draw_contour(c, PLOT, contour(field, grid, level), color=INK)
            px, py = PLOT.px(steady(_crossing_mm(row, level, step)), 0.0)
            c.backdrop(px - LABEL_W / 2, py - LABEL_H / 2, LABEL_W, LABEL_H, radius=3)
            c.text(px, py, decimal(level, 0), MIDDLE)
    _legend(c)
    return c.render()
