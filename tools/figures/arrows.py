"""Flechas con rótulo y ejes con nombre, para diagramas vectoriales y fasoriales.

`labelled_arrow` dibuja una flecha y su rótulo en el punto que se le diga; `axis_arrow`, una
flecha que sale de un centro con un ángulo (un eje o un vector espacial), con el nombre un poco
más allá de la punta. `Look` reúne el color, el trazo y la letra del rótulo, que lleva el mismo
color que la flecha.
"""

import math
from dataclasses import dataclass
from typing import Literal

from figures.geometry import polar
from figures.style import FONT_SIZE, INK, STROKE
from figures.svg import Canvas, Point, TextStyle

type Anchor = Literal["start", "middle", "end"]

MIN_LENGTH = 1.0   # px: una flecha más corta no tiene dirección visible y no se dibuja
AXIS_GAP = 14.0    # px entre la punta de un eje y su nombre


@dataclass(frozen=True)
class Look:
    """Aspecto de una flecha y de su rótulo."""

    color: str = INK
    width: float = STROKE
    dashed: bool = False
    size: float = FONT_SIZE
    anchor: Anchor = "middle"
    italic: bool = False

    @property
    def text(self) -> TextStyle:
        return TextStyle(size=self.size, anchor=self.anchor, color=self.color, italic=self.italic)


def _caption(c: Canvas, at: Point, label: str | None, look: Look) -> None:
    if label is not None:
        c.text(at[0], at[1], label, look.text)


def labelled_arrow(
    c: Canvas, start: Point, end: Point, label: str | None, at: Point, look: Look = Look(),
) -> None:
    """Flecha de `start` a `end` con `label` en `at`; sin rótulo si `label` es None.

    Un rótulo vacío ("") se escribe igualmente, como un `<text>` sin contenido.
    """
    if math.dist(start, end) < MIN_LENGTH:
        return
    c.arrow([start, end], color=look.color, width=look.width, dashed=look.dashed)
    _caption(c, at, label, look)


def axis_arrow(
    c: Canvas, center: Point, length: float, angle_deg: float, label: str | None,
    look: Look = Look(), *, back: float = 0.0, gap: float = AXIS_GAP, head: bool = True,
) -> Point:
    """Eje o vector desde `center` con el ángulo dado; devuelve la punta.

    `back` lo prolonga esos píxeles por detrás del centro, `gap` separa el rótulo de la punta y,
    sin `head`, es una línea sin punta.
    """
    start = polar(center, back, angle_deg + 180)
    end = polar(center, length, angle_deg)
    at = polar(center, length + gap, angle_deg)
    if head:
        labelled_arrow(c, start, end, label, at, look)
    else:
        c.line([start, end], color=look.color, width=look.width, dashed=look.dashed)
        _caption(c, at, label, look)
    return end


__all__ = ["AXIS_GAP", "MIN_LENGTH", "Anchor", "Look", "axis_arrow", "labelled_arrow"]
