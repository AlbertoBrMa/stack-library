"""Dibujo en perspectiva para las figuras de vectores y coordenadas de *Electromagnetismo y ondas*.

`Oblique` proyecta puntos del espacio (x, y, z) sobre el papel con una perspectiva caballera:
y hacia la derecha, z hacia arriba y x hacia el lector, en diagonal hacia abajo a la izquierda y
acortado. Las funciones dibujan ejes, segmentos, flechas y arcos dados en coordenadas del espacio.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from figures.style import INK, MUTE, SMALL_SIZE, STROKE, THIN
from figures.svg import Canvas, Point, TextStyle

type Vec3 = tuple[float, float, float]

DEPTH: Final = 0.55                # acortamiento del eje x, que sale del papel
DEPTH_ANGLE: Final = math.radians(215)   # dirección en pantalla del eje x
AXIS_GAP: Final = 14.0             # px entre la punta de un eje y su nombre
ARC_STEPS: Final = 48
MIN_ARC_POINTS: Final = 2


@dataclass(frozen=True)
class Oblique:
    """Proyección caballera: `origin` es el píxel del origen y `scale`, píxeles por unidad."""

    origin: Point
    scale: float

    def px(self, p: Vec3) -> Point:
        x, y, z = p
        ox, oy = self.origin
        dx = DEPTH * x * math.cos(DEPTH_ANGLE)
        dy = -DEPTH * x * math.sin(DEPTH_ANGLE)
        return ox + self.scale * (y + dx), oy + self.scale * (dy - z)


def path3(
    c: Canvas, proj: Oblique, points: Sequence[Vec3], *,
    color: str = INK, width: float = STROKE, dashed: bool = False,
) -> None:
    c.line([proj.px(p) for p in points], color=color, width=width, dashed=dashed)


def arrow3(
    c: Canvas, proj: Oblique, start: Vec3, end: Vec3, *, color: str = INK, width: float = STROKE,
) -> None:
    c.arrow([proj.px(start), proj.px(end)], color=color, width=width)


def label3(
    c: Canvas, proj: Oblique, p: Vec3, text: str, *,
    color: str = INK, offset: Point = (0.0, 0.0), anchor: str = "middle", italic: bool = False,
) -> None:
    x, y = proj.px(p)
    c.text(x + offset[0], y + offset[1], text,
           TextStyle(anchor=anchor, color=color, italic=italic))


def axes3(c: Canvas, proj: Oblique, length: float, names: Sequence[str] = ("x", "y", "z")) -> None:
    """Los tres ejes desde el origen, finos y grises, con su nombre pasada la punta."""
    style = TextStyle(size=SMALL_SIZE, color=MUTE, italic=True)
    for k, name in enumerate(names):
        tip = [0.0, 0.0, 0.0]
        tip[k] = length
        end = proj.px((tip[0], tip[1], tip[2]))
        c.arrow([proj.px((0.0, 0.0, 0.0)), end], color=MUTE, width=THIN)
        ox, oy = proj.px((0.0, 0.0, 0.0))
        dist = math.hypot(end[0] - ox, end[1] - oy)
        ux, uy = (end[0] - ox) / dist, (end[1] - oy) / dist
        c.text(end[0] + ux * AXIS_GAP, end[1] + uy * AXIS_GAP, name, style)


def circle_points(
    center: Vec3, u: Vec3, v: Vec3, radius: float, start: float, stop: float,
    steps: int = ARC_STEPS,
) -> list[Vec3]:
    """Arco de circunferencia en el plano de los unitarios perpendiculares u y v."""
    count = max(MIN_ARC_POINTS, steps)
    out: list[Vec3] = []
    for k in range(count + 1):
        a = start + (stop - start) * k / count
        ca, sa = radius * math.cos(a), radius * math.sin(a)
        out.append((center[0] + ca * u[0] + sa * v[0],
                    center[1] + ca * u[1] + sa * v[1],
                    center[2] + ca * u[2] + sa * v[2]))
    return out


def arc_arrow(
    c: Canvas, proj: Oblique, points: Sequence[Vec3], *, color: str = INK, width: float = THIN,
) -> None:
    """Arco con punta de flecha al final: el sentido de un ángulo o de un giro."""
    pixels = [proj.px(p) for p in points]
    c.line(pixels[:-1], color=color, width=width)
    c.arrow(pixels[-2:], color=color, width=width)


__all__ = [
    "DEPTH", "Oblique", "Vec3", "arc_arrow", "arrow3", "axes3", "circle_points", "label3", "path3",
]
