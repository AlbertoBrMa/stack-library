"""Marcas comunes de los planos s y z: polos (aspas), ceros (círculos huecos) y ejes.

Reciben el punto ya en píxeles, para que valgan tanto sobre un `Plot` (plano s) como sobre el
plano z, que tiene su propio centro y radio.
"""

from figures.style import BG, INK, MUTE, STROKE, THIN
from figures.svg import Canvas, Point

MARK_SIZE = 6.0   # px, media diagonal del aspa y radio del círculo
MARK_WIDTH = STROKE + 0.5   # el aspa, algo más gruesa que las curvas para que destaque


def pole_mark(c: Canvas, at: Point, *, color: str = INK) -> None:
    """Un polo: un aspa centrada en `at`."""
    x, y = at
    m = MARK_SIZE
    c.line([(x - m, y - m), (x + m, y + m)], color=color, width=MARK_WIDTH)
    c.line([(x - m, y + m), (x + m, y - m)], color=color, width=MARK_WIDTH)


def zero_mark(c: Canvas, at: Point, *, color: str = INK) -> None:
    """Un cero: un círculo hueco centrado en `at`."""
    c.circle(at[0], at[1], MARK_SIZE, fill=BG, stroke=color)


def axis_line(c: Canvas, start: Point, end: Point) -> None:
    """Un eje real o imaginario, fino y apagado para que no compita con las marcas."""
    c.line([start, end], color=MUTE, width=THIN)


__all__ = ["MARK_SIZE", "MARK_WIDTH", "axis_line", "pole_mark", "zero_mark"]
