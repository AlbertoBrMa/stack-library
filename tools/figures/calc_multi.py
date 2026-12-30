"""Superficies y sólidos en perspectiva para la parte V de *Cálculo* (varias variables).

`View` es una proyección ortográfica girada: el eje z del problema sale hacia arriba en el papel
y el plano xy se ve desde arriba con un ángulo de elevación y un acimut. Las figuras arman una
escena con caras (`Face`, agrupadas en `Solid`) y trazos (`Stroke`) y `draw_scene` la pinta de
atrás adelante (algoritmo del pintor): lo que está más cerca tapa lo de detrás, sin calcular
intersecciones. Basta para superficies z = f(x, y) en malla y para prismas sobre una rejilla.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Final

from figures.plot_axes import spaced
from figures.style import BG, INK, MUTE, SMALL_SIZE, STROKE, THIN
from figures.svg import Canvas, Point, TextStyle, arrow_head, shorten

type Vec3 = tuple[float, float, float]
type Surface = Callable[[float, float], float]

DEPTH_DIGITS: Final = 6      # redondeo de la profundidad al ordenar: un empate no depende de libm
LINE_LIFT: Final = 1e-3      # px hacia el lector: un trazo sobre una cara se pinta encima de ella
AXIS_GAP: Final = 12.0       # px entre la punta de un eje y su nombre
ARROW_BACK: Final = 8.0      # px que se acorta el trazo para que no asome por la punta


@dataclass(frozen=True)
class View:
    """Proyección: `origin` es el píxel del origen; `scale` y `z_scale`, píxeles por unidad."""

    origin: Point
    scale: float
    z_scale: float
    azimuth: float      # radianes: giro del plano xy alrededor del eje z
    elevation: float    # radianes: 0 es mirar de lado; π/2, desde arriba

    def _rotated(self, p: Vec3) -> tuple[float, float, float]:
        x, y, z = p
        ca, sa = math.cos(self.azimuth), math.sin(self.azimuth)
        across = (x * ca - y * sa) * self.scale
        away = (x * sa + y * ca) * self.scale
        return across, away, z * self.z_scale

    def px(self, p: Vec3) -> Point:
        across, away, up = self._rotated(p)
        ce, se = math.cos(self.elevation), math.sin(self.elevation)
        return self.origin[0] + across, self.origin[1] - (up * ce + away * se)

    def depth(self, p: Vec3) -> float:
        """Cercanía al lector, en píxeles: cuanto mayor, más delante."""
        _, away, up = self._rotated(p)
        return up * math.sin(self.elevation) - away * math.cos(self.elevation)


@dataclass(frozen=True)
class Face:
    """Polígono plano del espacio con su relleno y su borde."""

    points: Sequence[Vec3]
    fill: str = BG
    stroke: str = MUTE


@dataclass(frozen=True)
class Solid:
    """Caras que se ordenan juntas, por el centro del conjunto (un prisma, una celda de malla)."""

    faces: Sequence[Face]


@dataclass(frozen=True)
class Stroke:
    """Línea quebrada del espacio; con `arrow`, termina en punta."""

    points: Sequence[Vec3]
    color: str = INK
    width: float = STROKE
    dashed: bool = False
    arrow: bool = False
    lift: float = 0.0   # px hacia el lector al ordenar: el trazo no se hunde en la malla


@dataclass
class Scene:
    solids: list[Solid] = field(default_factory=list)
    strokes: list[Stroke] = field(default_factory=list)


def _mean_depth(view: View, points: Sequence[Vec3]) -> float:
    return sum(view.depth(p) for p in points) / len(points)


def _paint_solid(c: Canvas, view: View, solid: Solid) -> None:
    ordered = sorted(solid.faces, key=lambda f: round(_mean_depth(view, f.points), DEPTH_DIGITS))
    for face in ordered:
        c.polygon([view.px(p) for p in face.points], fill=face.fill, stroke=face.stroke)


def _paint_segment(c: Canvas, view: View, stroke: Stroke, a: Vec3, b: Vec3, last: bool) -> None:
    start, end = view.px(a), view.px(b)
    if last and stroke.arrow:
        c.line([start, shorten(end, start, ARROW_BACK)], color=stroke.color, width=stroke.width)
        c.polygon(arrow_head(end, start), fill=stroke.color)
        return
    c.line([start, end], color=stroke.color, width=stroke.width, dashed=stroke.dashed)


def _segments(stroke: Stroke) -> list[tuple[Vec3, Vec3, bool]]:
    pairs = list(zip(stroke.points, stroke.points[1:], strict=False))
    return [(a, b, k == len(pairs) - 1) for k, (a, b) in enumerate(pairs)]


def draw_scene(c: Canvas, view: View, scene: Scene) -> None:
    """Pinta sólidos y tramos de trazo de atrás adelante; a igual profundidad, en su orden."""
    items: list[tuple[float, int, Solid | tuple[Stroke, Vec3, Vec3, bool]]] = []
    for solid in scene.solids:
        points = [p for face in solid.faces for p in face.points]
        items.append((_mean_depth(view, points), len(items), solid))
    for stroke in scene.strokes:
        for a, b, last in _segments(stroke):
            depth = _mean_depth(view, (a, b)) + LINE_LIFT + stroke.lift
            items.append((depth, len(items), (stroke, a, b, last)))
    for _, _, item in sorted(items, key=lambda it: (round(it[0], DEPTH_DIGITS), it[1])):
        if isinstance(item, Solid):
            _paint_solid(c, view, item)
        else:
            _paint_segment(c, view, *item)


def surface(
    f: Surface, x_span: tuple[float, float], y_span: tuple[float, float], n: int, *,
    fill: str = BG, stroke: str = MUTE,
) -> list[Solid]:
    """Malla de n por n cuadriláteros sobre la superficie z = f(x, y)."""
    xs, ys = spaced(*x_span, n), spaced(*y_span, n)
    cells = []
    for i in range(n):
        for j in range(n):
            x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            face = Face([(x, y, f(x, y)) for x, y in corners], fill=fill, stroke=stroke)
            cells.append(Solid([face]))
    return cells


def curve_on(f: Surface, path: Sequence[Point]) -> list[Vec3]:
    """Puntos del plano xy subidos a la superficie z = f(x, y)."""
    return [(x, y, f(x, y)) for x, y in path]


def prism(
    x_span: tuple[float, float], y_span: tuple[float, float], height: float, *,
    fill: str = BG, top: str = BG, stroke: str = MUTE,
) -> Solid:
    """Caja de base [x0, x1] por [y0, y1] apoyada en z = 0, con la tapa de otro color."""
    (x0, x1), (y0, y1) = x_span, y_span
    h = height

    def side(a: Point, b: Point) -> Face:
        return Face([(a[0], a[1], 0.0), (b[0], b[1], 0.0), (b[0], b[1], h), (a[0], a[1], h)],
                    fill=fill, stroke=stroke)

    base = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    sides = [side(base[k], base[(k + 1) % len(base)]) for k in range(len(base))]
    lid = Face([(x, y, h) for x, y in base], fill=top, stroke=stroke)
    return Solid([*sides, lid])


def axis_strokes(lengths: Vec3, *, color: str = MUTE) -> list[Stroke]:
    """Los tres ejes desde el origen, finos y con punta, como trazos de la escena."""
    tips: list[Vec3] = [(lengths[0], 0.0, 0.0), (0.0, lengths[1], 0.0), (0.0, 0.0, lengths[2])]
    return [Stroke([(0.0, 0.0, 0.0), tip], color=color, width=THIN, arrow=True) for tip in tips]


def axis_names(
    c: Canvas, view: View, lengths: Vec3, names: Sequence[str] = ("x", "y", "z"),
) -> None:
    """Nombre de cada eje un poco más allá de su punta, en la dirección del eje."""
    style = TextStyle(size=SMALL_SIZE, color=MUTE, italic=True)
    ox, oy = view.px((0.0, 0.0, 0.0))
    for k, name in enumerate(names):
        tip = [0.0, 0.0, 0.0]
        tip[k] = lengths[k]
        ex, ey = view.px((tip[0], tip[1], tip[2]))
        dist = math.hypot(ex - ox, ey - oy)
        if dist == 0:      # eje visto de punta: el nombre va sobre el origen
            c.text(ex, ey - AXIS_GAP, name, style)
            continue
        c.text(ex + (ex - ox) / dist * AXIS_GAP, ey + (ey - oy) / dist * AXIS_GAP, name, style)


__all__ = [
    "Face", "Scene", "Solid", "Stroke", "Surface", "Vec3", "View", "axis_names", "axis_strokes",
    "curve_on", "draw_scene", "prism", "surface",
]
