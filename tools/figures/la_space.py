"""Piezas de las figuras de la parte III de *Álgebra lineal*: flechas encadenadas (un vector
escrito como suma de pasos a lo largo de una base).

Se apoyan en `VectorPlane`: todo entra en coordenadas del plano, no en píxeles. Los ejes con
otros nombres (c₁ y c₂, por ejemplo) son `VectorPlane.axes(c, names=...)`.
"""

from collections.abc import Sequence

from figures.la_plane import Vec2, VectorPlane
from figures.style import INK, THIN
from figures.svg import Canvas


def chain(plane: VectorPlane, c: Canvas, steps: Sequence[Vec2], *, start: Vec2 = (0.0, 0.0),
          color: str = INK) -> Vec2:
    """Flechas discontinuas puestas una tras otra; devuelve el punto al que llegan."""
    here = start
    for dx, dy in steps:
        tip = (here[0] + dx, here[1] + dy)
        c.arrow([plane.px(here), plane.px(tip)], color=color, dashed=True, width=THIN)
        here = tip
    return here


__all__ = ["chain"]
