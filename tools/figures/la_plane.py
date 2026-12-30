"""El plano de *Álgebra lineal*: vectores, rejillas transformadas y la imagen del cuadrado unidad.

`VectorPlane` es un `ComplexPlane` (la misma escala en los dos ejes, para que los ángulos y las
longitudes se vean sin deformar) que habla en pares (x, y). Una matriz de 2 por 2 se pasa como
((a, b), (c, d)): la primera fila es la de la x de la imagen. Las rectas de la rejilla
transformada se recortan al cuadrado visible, así que una matriz que estira mucho no se sale.

Aquí están también las piezas que comparte con `la_vec.FramedPlane` (el recorte a una ventana,
las marcas enteras, los arcos redondeados) y las cuentas de 2 por 2 de las figuras (`apply`,
`compose`, `project`).
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import Final

from figures.calc_common import arc_points
from figures.calc_func import AxisNames, origin_axes
from figures.calc_series_complex import ComplexPlane
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, Point, TextStyle

type Vec2 = tuple[float, float]
type Matrix2 = tuple[Vec2, Vec2]
type Span = tuple[float, float]

IDENTITY: Final[Matrix2] = ((1.0, 0.0), (0.0, 1.0))
CIRCLE_STEPS: Final = 120
SQUARE_OPACITY: Final = 0.6
LABEL_OFFSET: Final[Point] = (6, -10)
PARALLEL_EPS: Final = 1e-12     # una recta paralela a un borde no lo corta
TICK_EPS: Final = 1e-9          # una marca justo en el borde cuenta como dentro
NAMES: Final = AxisNames("x", "y")
DIGITS: Final = 9               # redondeo de lo que da la libm, para no depender del último bit


def apply(a: Matrix2, v: Vec2) -> Vec2:
    """A·v para una matriz de 2 por 2 y un vector del plano."""
    (a11, a12), (a21, a22) = a
    return (a11 * v[0] + a12 * v[1], a21 * v[0] + a22 * v[1])


def compose(a: Matrix2, b: Matrix2) -> Matrix2:
    """A·B: primero se aplica B y después A."""
    (a11, a12), (a21, a22) = a
    (b11, b12), (b21, b22) = b
    return ((a11 * b11 + a12 * b21, a11 * b12 + a12 * b22),
            (a21 * b11 + a22 * b21, a21 * b12 + a22 * b22))


def project(u: Vec2, onto: Vec2) -> Vec2:
    """Proyección ortogonal de u sobre la recta de `onto`: (u·onto / onto·onto)·onto."""
    k = (u[0] * onto[0] + u[1] * onto[1]) / (onto[0] * onto[0] + onto[1] * onto[1])
    return (k * onto[0], k * onto[1])


def clip_to_window(p: Vec2, q: Vec2, xs: Span, ys: Span) -> tuple[Vec2, Vec2] | None:
    """Trozo de la recta p→q (prolongada en los dos sentidos) que cae en xs por ys."""
    lo, hi = -math.inf, math.inf
    for start, delta, (low, high) in ((p[0], q[0] - p[0], xs), (p[1], q[1] - p[1], ys)):
        if abs(delta) < PARALLEL_EPS:
            if not low <= start <= high:
                return None
            continue
        t1, t2 = (low - start) / delta, (high - start) / delta
        lo, hi = max(lo, min(t1, t2)), min(hi, max(t1, t2))
    if lo >= hi:
        return None
    return ((p[0] + lo * (q[0] - p[0]), p[1] + lo * (q[1] - p[1])),
            (p[0] + hi * (q[0] - p[0]), p[1] + hi * (q[1] - p[1])))


def integer_ticks(span: Span, step: float) -> list[float]:
    """Múltiplos de `step` dentro de `span`, sin el cero (lo marca el cruce de los ejes)."""
    first = math.ceil(span[0] / step - TICK_EPS)
    last = math.floor(span[1] / step + TICK_EPS)
    return [k * step for k in range(first, last + 1) if k != 0]


def rounded_arc(radius: float, start: float, stop: float, steps: int) -> list[Vec2]:
    """`calc_common.arc_points` con cada coordenada redondeada a `DIGITS` cifras."""
    return [(round(x, DIGITS), round(y, DIGITS))
            for x, y in arc_points(radius, start, stop, steps)]


@dataclass(frozen=True)
class VectorPlane:
    """Plano de -extent a extent, centrado en (cx, cy), con `scale` px por unidad."""

    cx: float
    cy: float
    scale: float
    extent: float

    @cached_property
    def plane(self) -> ComplexPlane:
        return ComplexPlane(self.cx, self.cy, self.scale, self.extent)

    @property
    def visible(self) -> tuple[Span, Span]:
        """Rangos de x y de y que se ven, en unidades del plano."""
        return (-self.extent, self.extent), (-self.extent, self.extent)

    @cached_property
    def frame(self) -> Plot:
        """El `Plot` de la parte visible, sobre el que se dibujan los ejes."""
        return self.plane.plot

    def px(self, v: Vec2) -> Point:
        return self.plane.px(complex(*v))

    def axes(self, c: Canvas, tick_step: float | None = 1.0, names: AxisNames = NAMES) -> None:
        """Ejes con punta, rotulados con `names` («x» e «y»), y marcas cada `tick_step`."""
        xs, ys = self.visible
        x_marks = ticks(integer_ticks(xs, tick_step)) if tick_step else []
        y_marks = ticks(integer_ticks(ys, tick_step)) if tick_step else []
        origin_axes(self.frame, c, x_marks, y_marks, names, color=MUTE)

    def vector(
        self, c: Canvas, v: Vec2, *, start: Vec2 = (0.0, 0.0), color: str = INK,
        label: str | None = None, offset: Point = LABEL_OFFSET,
    ) -> None:
        """Flecha de `start` a `start + v`, con su nombre junto a la punta."""
        tip = (start[0] + v[0], start[1] + v[1])
        c.arrow([self.px(start), self.px(tip)], color=color)
        if label is not None:
            self.label(c, tip, label, color=color, offset=offset)

    def label(
        self, c: Canvas, at: Vec2, text: str, *, color: str = INK,
        anchor: str = "start", offset: Point = LABEL_OFFSET,
    ) -> None:
        x, y = self.px(at)
        c.text(x + offset[0], y + offset[1], text,
               TextStyle(size=SMALL_SIZE, color=color, anchor=anchor))

    def segment(self, c: Canvas, p: Vec2, q: Vec2, *, color: str = MUTE,
                dashed: bool = True, width: float = THIN) -> None:
        c.line([self.px(p), self.px(q)], color=color, dashed=dashed, width=width)

    def line_through(self, c: Canvas, p: Vec2, q: Vec2, *, color: str = MUTE,
                     dashed: bool = False, width: float = THIN) -> None:
        """La recta que pasa por p y q, recortada a la parte visible."""
        piece = clip_to_window(p, q, *self.visible)
        if piece is not None:
            self.segment(c, *piece, color=color, dashed=dashed, width=width)

    def grid_image(self, c: Canvas, a: Matrix2 = IDENTITY, *, reach: int | None = None,
                   color: str = MUTE) -> None:
        """Imagen por A de las rectas x = k e y = k (k entero de -reach a reach)."""
        n = int(self.extent) if reach is None else reach
        for k in range(-n, n + 1):
            for p, q in (((k, 0.0), (k, 1.0)), ((0.0, k), (1.0, k))):
                self.line_through(c, apply(a, p), apply(a, q), color=color)

    def square_image(self, c: Canvas, a: Matrix2 = IDENTITY, *, fill: str = BLUE_BG,
                     stroke: str = BLUE) -> None:
        """Imagen por A del cuadrado unidad: un paralelogramo de lados A·e1 y A·e2."""
        corners: Sequence[Vec2] = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        c.polygon([self.px(apply(a, p)) for p in corners], fill=fill, stroke=stroke,
                  opacity=SQUARE_OPACITY)

    def circle_image(self, c: Canvas, a: Matrix2 = IDENTITY, *, radius: float = 1.0,
                     color: str = BLUE, dashed: bool = False) -> None:
        """Imagen por A de la circunferencia de radio `radius`: una elipse (o un segmento)."""
        ring = rounded_arc(radius, 0.0, math.tau, CIRCLE_STEPS)
        c.line([self.px(apply(a, p)) for p in ring], color=color, dashed=dashed)

    def dot(self, c: Canvas, v: Vec2, *, color: str = INK, hollow: bool = False) -> None:
        self.plane.dot(c, complex(*v), color=color, hollow=hollow)


__all__ = [
    "DIGITS", "IDENTITY", "NAMES", "Matrix2", "Span", "Vec2", "VectorPlane", "apply",
    "clip_to_window", "compose", "integer_ticks", "project", "rounded_arc",
]
