"""Capítulo 24: la idea de Green; las circulaciones de los lados interiores se anulan."""

from typing import Final

from figures.calc_vector import loop_arrow
from figures.style import BLUE, MUTE, THIN
from figures.svg import Canvas, Point

CELLS: Final = 3
CELL: Final = 100.0
MARGIN: Final = 30.0
LOOP_R: Final = 22.0
OFFSET: Final = 7.0          # separación de las dos flechas de un lado interior respecto al lado
HALF_ARROW: Final = 26.0     # media longitud de esas flechas
BORDER_W: Final = 3.0
SIZE: Final = CELLS * CELL + 2 * MARGIN


def corner(i: int, j: int) -> Point:
    """Esquina (i, j) de la cuadrícula en píxeles; j crece hacia arriba."""
    return MARGIN + i * CELL, MARGIN + (CELLS - j) * CELL


def interior_edges(c: Canvas) -> None:
    for k in range(1, CELLS):
        for m in range(CELLS):
            x, _ = corner(k, 0)
            mid_y = corner(0, m)[1] - CELL / 2
            c.arrow([(x - OFFSET, mid_y + HALF_ARROW), (x - OFFSET, mid_y - HALF_ARROW)],
                    color=MUTE, width=THIN)
            c.arrow([(x + OFFSET, mid_y - HALF_ARROW), (x + OFFSET, mid_y + HALF_ARROW)],
                    color=MUTE, width=THIN)
            _, y = corner(0, k)
            mid_x = corner(m, 0)[0] + CELL / 2
            c.arrow([(mid_x - HALF_ARROW, y - OFFSET), (mid_x + HALF_ARROW, y - OFFSET)],
                    color=MUTE, width=THIN)
            c.arrow([(mid_x + HALF_ARROW, y + OFFSET), (mid_x - HALF_ARROW, y + OFFSET)],
                    color=MUTE, width=THIN)


def border(c: Canvas) -> None:
    ring = [corner(0, 0), corner(CELLS, 0), corner(CELLS, CELLS), corner(0, CELLS)]
    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        for m in range(CELLS):
            p = (a[0] + (b[0] - a[0]) * m / CELLS, a[1] + (b[1] - a[1]) * m / CELLS)
            q = (a[0] + (b[0] - a[0]) * (m + 0.6) / CELLS, a[1] + (b[1] - a[1]) * (m + 0.6) / CELLS)
            c.arrow([p, q], color=BLUE, width=BORDER_W)
        c.line([a, b], color=BLUE, width=BORDER_W)


def draw() -> str:
    c = Canvas(SIZE, SIZE)
    for i in range(CELLS):
        for j in range(CELLS):
            x, y = corner(i, j)
            c.rect(x, y - CELL, CELL, CELL, radius=0, width=THIN)
            loop_arrow(c, x + CELL / 2, y - CELL / 2, LOOP_R, start=60.0, sweep=300.0)
    interior_edges(c)
    border(c)
    return c.render()
