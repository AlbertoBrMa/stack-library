"""Capítulo 7: equipotenciales esperadas en la hoja conductora A4 con dos electrodos."""

from typing import Final

from figures.em_fields import Grid, Vec, contour, draw_contour
from figures.em_model_electro import (
    SHEET_ELECTRODE_R,
    SHEET_H,
    SHEET_SPACING,
    SHEET_V0,
    SHEET_W,
    sheet_potential,
)
from figures.plot_axes import Plot, decimal
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

SCALE: Final = 2000.0                  # px por metro: la A4 mide 594 por 420 px
MARGIN: Final = 12.0
PLOT: Final = Plot(MARGIN, MARGIN, SHEET_W * SCALE, SHEET_H * SCALE,
                   (-SHEET_W / 2, SHEET_W / 2), (-SHEET_H / 2, SHEET_H / 2))
CELLS: Final = 4                       # imágenes por lado: basta para la figura y va rápido
GRID: Final = Grid(-SHEET_W / 2, SHEET_W / 2, -SHEET_H / 2, SHEET_H / 2, 120, 86)
LEVELS: Final = [0.5 * k for k in range(1, 10)]
POINTS: Final = [-0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03, 0.06]
LABEL_TOP: Final = 0.092               # los rótulos, como mucho a esta altura (m)
LABEL_SHIFT: Final = (-0.006, 0.006)   # m: el rótulo, un poco a la izquierda y encima
LEGEND_H: Final = 28.0
DOT_R: Final = 3.0


def label_spot(segments: list[tuple[Vec, Vec]]) -> Vec:
    """Punto más alto de la isolínea, sin salirse de la hoja: ahí va su rótulo."""
    x, y = max((p for seg in segments for p in seg), key=lambda p: p[1])
    return x + LABEL_SHIFT[0], min(y + LABEL_SHIFT[1], LABEL_TOP)


def potential(x: float, y: float) -> float:
    return sheet_potential(x, y, CELLS)


def draw() -> str:
    c = Canvas(SHEET_W * SCALE + 2 * MARGIN, SHEET_H * SCALE + 2 * MARGIN + LEGEND_H)
    c.rect(PLOT.left, PLOT.top, PLOT.width, PLOT.height, radius=0)
    for level in LEVELS:
        segments = contour(potential, GRID, level)
        draw_contour(c, PLOT, segments, color=BLUE)
        PLOT.label(c, *label_spot(segments), decimal(level, 1), color=BLUE)
    for x, fill in ((-SHEET_SPACING / 2, YEL_BG), (SHEET_SPACING / 2, BLUE_BG)):
        c.circle(*PLOT.px(x, 0.0), SHEET_ELECTRODE_R * SCALE, fill=fill, stroke=INK)
    for x in POINTS:
        c.circle(*PLOT.px(x, 0.0), DOT_R, fill=YEL)
    c.text(PLOT.left + PLOT.width / 2, PLOT.bottom + LEGEND_H / 2 + MARGIN / 2,
           f"electrodo amarillo a {SHEET_V0:.0f} V, azul a 0 V; isolíneas cada 0,5 V;"
           " puntos: medidas de la tabla", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
