"""Planos con una ventana que no es simétrica, para las figuras de vectores de *Álgebra lineal*.

`FramedPlane` es un `la_plane.VectorPlane` (misma escala en los dos ejes, mismo dibujo de
flechas, rótulos, puntos y paralelogramos) cuya parte visible es el rectángulo
`x_range` por `y_range`, que contiene el origen. Sirve para las figuras que viven casi enteras en
el primer cuadrante: no gastan sitio en tres cuadrantes vacíos. Solo cambia la parte visible
(`visible` y `frame`): los ejes y las rectas de `VectorPlane` se recortan solos a esa ventana.
Se construye con `FramedPlane.window(cx, cy, escala, rango_x, rango_y)`, donde
(cx, cy) es el píxel del origen.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import Final

from figures.la_plane import DIGITS, Matrix2, Span, Vec2, VectorPlane, apply, rounded_arc
from figures.linalg import unit
from figures.plot_axes import Plot
from figures.style import BLUE, BLUE_BG, MUTE, THIN
from figures.svg import Canvas

ARC_STEPS: Final = 24
SHAPE_OPACITY: Final = 0.7
# Una F: no tiene ninguna simetría, así que se ve si una transformación la gira o la refleja.
LETTER_F: Final[tuple[Vec2, ...]] = (
    (0.0, 0.0), (0.35, 0.0), (0.35, 0.6), (0.9, 0.6), (0.9, 0.9), (0.35, 0.9),
    (0.35, 1.15), (1.1, 1.15), (1.1, 1.5), (0.0, 1.5),
)


class WindowError(ValueError):
    def __init__(self, span: Span) -> None:
        super().__init__(f"la ventana tiene que contener el origen y no ser vacía: {span}")


def _check(span: Span) -> None:
    if not span[0] <= 0.0 <= span[1] or span[0] == span[1]:
        raise WindowError(span)


@dataclass(frozen=True)
class FramedPlane(VectorPlane):
    """`VectorPlane` con la parte visible en x_range por y_range (en unidades del plano)."""

    x_range: Span = (-1.0, 1.0)
    y_range: Span = (-1.0, 1.0)

    @classmethod
    def window(cls, cx: float, cy: float, scale: float, xs: Span, ys: Span) -> "FramedPlane":
        _check(xs)
        _check(ys)
        reach = max(abs(v) for v in (*xs, *ys))
        return cls(cx, cy, scale, reach, xs, ys)

    @cached_property
    def frame(self) -> Plot:
        (x0, x1), (y0, y1) = self.x_range, self.y_range
        return Plot(self.cx + x0 * self.scale, self.cy - y1 * self.scale,
                    (x1 - x0) * self.scale, (y1 - y0) * self.scale, self.x_range, self.y_range)

    @property
    def visible(self) -> tuple[Span, Span]:
        return self.x_range, self.y_range


def right_angle_mark(plane: VectorPlane, c: Canvas, corner: Vec2, along: Vec2, across: Vec2,
                     size: float, *, color: str = MUTE) -> None:
    """Cuadradito de lado `size` (unidades del plano) en `corner`, entre dos direcciones."""
    a, b = unit(along), unit(across)
    p1 = (corner[0] + size * a[0], corner[1] + size * a[1])
    p3 = (corner[0] + size * b[0], corner[1] + size * b[1])
    p2 = (p1[0] + size * b[0], p1[1] + size * b[1])
    c.line([plane.px(p1), plane.px(p2), plane.px(p3)], color=color, width=THIN)


def angle_arc(plane: VectorPlane, c: Canvas, start: Vec2, stop: Vec2, radius: float, *,
              color: str = MUTE) -> Vec2:
    """Arco desde el origen entre las direcciones `start` y `stop`; devuelve su punto medio."""
    a0 = round(math.atan2(start[1], start[0]), DIGITS)
    a1 = round(math.atan2(stop[1], stop[0]), DIGITS)
    ring = rounded_arc(radius, a0, a1, ARC_STEPS)
    c.line([plane.px(p) for p in ring], color=color, width=THIN)
    return ring[len(ring) // 2]


def shape_image(plane: VectorPlane, c: Canvas, a: Matrix2, shape: Sequence[Vec2] = LETTER_F,
                *, fill: str = BLUE_BG, stroke: str = BLUE) -> None:
    """Imagen por A de un polígono (por defecto, la letra F), rellena y translúcida."""
    c.polygon([plane.px(apply(a, p)) for p in shape], fill=fill, stroke=stroke,
              opacity=SHAPE_OPACITY)


def shape_outline(plane: VectorPlane, c: Canvas, shape: Sequence[Vec2] = LETTER_F, *,
                  color: str = MUTE) -> None:
    """El polígono sin transformar, solo el contorno fino: la referencia de la figura."""
    c.line([plane.px(p) for p in (*shape, shape[0])], color=color, width=THIN)


__all__ = [
    "LETTER_F",
    "FramedPlane",
    "Span",
    "WindowError",
    "angle_arc",
    "right_angle_mark",
    "shape_image",
    "shape_outline",
]
