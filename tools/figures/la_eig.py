"""Diagramas de estados de la parte IV de *Álgebra lineal* (las gráficas de convergencia, en
`la_logplot`).

`self_loop` completa a `dsa.draw_graph`, que no dibuja aristas de un nodo a sí mismo: un bucle
encima del nodo, con la probabilidad de quedarse en el estado.
"""

import math
from typing import Final

from figures.style import INK, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle, arrow_head, num

LOOP_SPREAD: Final = 0.5       # cos 60°: los extremos del bucle salen a ±60° de la vertical
LOOP_RISE: Final = math.sqrt(3) / 2
LOOP_HEIGHT: Final = 1.9       # altura de los puntos de control, en radios del nodo
LOOP_WIDTH: Final = 1.4        # separación horizontal de los puntos de control, en radios
LOOP_PEAK: Final = 0.75        # una cúbica simétrica sube 3/4 de la altura de sus controles
LOOP_TEXT_GAP: Final = 10.0


def self_loop(c: Canvas, center: Point, r: float, label: str, *, color: str = INK) -> None:
    """Bucle con punta encima del nodo de radio r en `center`, rotulado con `label` encima."""
    x, y = center
    start = (x - r * LOOP_SPREAD, y - r * LOOP_RISE)
    end = (x + r * LOOP_SPREAD, y - r * LOOP_RISE)
    top = y - r * (1 + LOOP_HEIGHT)
    first, second = (x - r * LOOP_WIDTH, top), (x + r * LOOP_WIDTH, top)
    curve = " ".join(f"{num(px)} {num(py)}" for px, py in (first, second, end))
    c.path(f"M {num(start[0])} {num(start[1])} C {curve}", stroke=color)
    c.polygon(arrow_head(end, second), fill=color)
    peak = y - r * (1 + LOOP_HEIGHT * LOOP_PEAK)
    c.text(x, peak - LOOP_TEXT_GAP, label, TextStyle(size=SMALL_SIZE, color=color, mono=True))


__all__ = ["self_loop"]
