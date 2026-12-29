"""Piezas de dibujo de los capítulos 9 a 11 de *Electromagnetismo y ondas*.

Equipotenciales de una solución en rejilla, un plano conductor a masa con su rayado, nodos de
una rejilla (el condensador entre dos nodos es el de `em_induction`, con `NETWORK_PLATES`).
"""

from collections.abc import Sequence
from typing import Final

from figures.em_fields import Grid, ScalarField, contour, draw_contour
from figures.plot_axes import Plot
from figures.style import INK, MUTE, THIN
from figures.svg import Canvas, Point

HATCH_GAP: Final = 9.0        # px entre rayas del plano a masa
HATCH_DEPTH: Final = 8.0      # px que bajan las rayas
GROUND_WIDTH: Final = 3.0
NODE_R: Final = 4.0


def equipotentials(
    c: Canvas, plot: Plot, potential: ScalarField, grid: Grid, levels: Sequence[float], *,
    color: str = MUTE, dashed: bool = False,
) -> None:
    """Una isolínea por nivel, con los cuadrados en marcha de `em_fields` sobre `grid`."""
    for level in levels:
        draw_contour(c, plot, contour(potential, grid, level), color=color, dashed=dashed)


def ground_plane(c: Canvas, x0: float, x1: float, y: float, *, color: str = INK) -> None:
    """Plano conductor a masa visto de canto: trazo grueso con rayas inclinadas por debajo."""
    c.line([(x0, y), (x1, y)], color=color, width=GROUND_WIDTH)
    x = x0 + HATCH_GAP / 2
    while x < x1:
        c.line([(x, y), (x - HATCH_DEPTH, y + HATCH_DEPTH)], color=color, width=THIN)
        x += HATCH_GAP


def node(c: Canvas, at: Point, *, fill: str, r: float = NODE_R) -> None:
    c.circle(*at, r, fill=fill, stroke=INK)


__all__ = ["NODE_R", "equipotentials", "ground_plane", "node"]
