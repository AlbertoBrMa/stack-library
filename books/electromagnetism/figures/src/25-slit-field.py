"""Capítulo 25: el campo Ez tras una pantalla con una rendija ancha y con una estrecha (FDTD 2D)."""

import math

from figures.em_fields import Grid, contour, draw_contour
from figures.em_model_radiation_fdtd import Field2D, run_2d
from figures.plot_axes import Plot, decimal
from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

NX, NY, STEPS = 100, 81, 400                  # los de la etapa 5 del capítulo
CENTER, WALL_X, WALL_T = 40, 45, 10
SOURCE = (20, CENTER)
PERIOD, RAMP = 40, 100                        # λ = 20 celdas con S = 0,5
GAPS = (20, 4)                                # distancia entre los nodos con Ez = 0
LEVELS = (0.4,)                               # isolíneas, en múltiplos del pico tras la pared ancha
PANEL_W, PANEL_H, LEFT, TOP, GAP = 450, 365, 40, 40, 70
TITLE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def wall(gap: int) -> list[tuple[int, int]]:
    return [(WALL_X + i, j) for i in range(WALL_T) for j in range(NY)
            if abs(j - CENTER) >= gap // 2]


def source(step: int) -> list[tuple[tuple[int, int], float]]:
    ramp = 0.5 - 0.5 * math.cos(math.pi * min(1.0, step / RAMP))
    return [(SOURCE, ramp * math.sin(2 * math.pi * step / PERIOD))]


def solid_wall(c: Canvas, p: Plot, gap: int) -> None:
    half = gap / 2
    for y0, y1 in ((0, CENTER - half), (CENTER + half, NY - 1)):
        x0, x1 = WALL_X, WALL_X + WALL_T - 1
        corners = [p.px(x0, y0), p.px(x1, y0), p.px(x1, y1), p.px(x0, y1)]
        c.polygon(corners, fill=MUTE, opacity=0.35, stroke=MUTE)


def panel(c: Canvas, top: float, gap: int, ez: Field2D, scale: float) -> None:
    p = Plot(LEFT, top, PANEL_W, PANEL_H, (0, NX - 1), (0, NY - 1))
    c.rect(LEFT, top, PANEL_W, PANEL_H, radius=0, width=1)
    grid = Grid(0, NX - 1, 0, NY - 1, NX, NY)

    def field(x: float, y: float) -> float:
        return ez[round(x)][round(y)]

    for level in LEVELS:
        draw_contour(c, p, contour(field, grid, level * scale), color=BLUE)
        draw_contour(c, p, contour(field, grid, -level * scale), color=YEL, dashed=True)
    solid_wall(c, p, gap)
    c.circle(*p.px(*SOURCE), 4, fill=INK, stroke=BG)
    c.text(LEFT, top - 16, f"rendija de {gap} celdas ({decimal(gap / 20)} λ)", TITLE)


def draw() -> str:
    fields = {gap: run_2d((NX, NY), STEPS, source, conductor=wall(gap)) for gap in GAPS}
    wide = fields[GAPS[0]]
    scale = max(abs(wide[i][j]) for i in range(WALL_X + WALL_T, NX) for j in range(NY))
    c = Canvas(PANEL_W + 2 * LEFT, TOP + 2 * PANEL_H + GAP + 20)
    for k, gap in enumerate(GAPS):
        panel(c, TOP + k * (PANEL_H + GAP), gap, fields[gap], scale)
    return c.render()
