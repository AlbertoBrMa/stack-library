"""Piezas de dibujo de la inducción de *Electromagnetismo y ondas* (capítulos 16 a 19).

Todo en píxeles: rejillas de marcas de un campo perpendicular al papel, flechas de un campo con su
rótulo, y los símbolos de circuito sencillos (resistencia, condensador, bobina y aparato de medida)
que necesitan los esquemas de campo, que no encajan en schemdraw porque llevan el campo dibujado
alrededor. El condensador es también el de las redes de los capítulos 10 y 11, con placas más
pequeñas (`NETWORK_PLATES`). Los números salen de `em_model_induction`.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from figures.em_fields import MARK_R, current_mark
from figures.style import BG, INK, SMALL_SIZE, STROKE, THIN
from figures.svg import Canvas, TextStyle

type Point = tuple[float, float]

ZIGZAG_TEETH: Final = 6        # dientes de la resistencia
ZIGZAG_HALF: Final = 6.0       # semianchura de los dientes, px
LEAD_FRACTION: Final = 0.2     # fracción de la resistencia que son terminales rectos
COIL_BUMPS: Final = 4          # semicírculos de la bobina
METER_R: Final = 15.0          # radio del círculo de un aparato de medida
LABEL_GAP: Final = 14.0        # separación de un rótulo respecto al símbolo


@dataclass(frozen=True)
class Plates:
    """Tamaño de un condensador (px): semilongitud de placa, separación y grosor de los cables."""

    half: float
    gap: float
    lead_width: float


CIRCUIT_PLATES: Final = Plates(half=12.0, gap=6.0, lead_width=STROKE)   # esquemas de campo
NETWORK_PLATES: Final = Plates(half=6.0, gap=3.0, lead_width=THIN)      # redes (capítulos 10 y 11)


def _along(start: Point, end: Point) -> tuple[float, Point, Point]:
    """Longitud, vector unitario a lo largo y normal (girada 90° en pantalla)."""
    length = math.dist(start, end)
    ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    return length, (ux, uy), (-uy, ux)


def _at(start: Point, u: Point, n: Point, s: float, t: float) -> Point:
    return start[0] + u[0] * s + n[0] * t, start[1] + u[1] * s + n[1] * t


def field_marks(
    c: Canvas, xs: Sequence[float], ys: Sequence[float], *, into: bool, r: float = MARK_R,
) -> None:
    """Rejilla de marcas de un campo perpendicular al papel: cruces si entra, puntos si sale."""
    for x in xs:
        for y in ys:
            current_mark(c, x, y, into, r=r, fill=BG)


def label(c: Canvas, x: float, y: float, text: str, *, color: str = INK,
          anchor: str = "middle", small: bool = False) -> None:
    size = SMALL_SIZE if small else TextStyle().size
    c.text(x, y, text, TextStyle(anchor=anchor, color=color, size=size))


def resistor(c: Canvas, start: Point, end: Point, *, color: str = INK) -> Point:
    """Resistencia en zigzag entre dos puntos; devuelve el punto medio (para el rótulo)."""
    length, u, n = _along(start, end)
    lead = length * LEAD_FRACTION
    body = length - 2 * lead
    points = [start, _at(start, u, n, lead, 0.0)]
    for k in range(ZIGZAG_TEETH):
        side = ZIGZAG_HALF if k % 2 == 0 else -ZIGZAG_HALF
        points.append(_at(start, u, n, lead + body * (k + 0.5) / ZIGZAG_TEETH, side))
    points += [_at(start, u, n, length - lead, 0.0), end]
    c.line(points, color=color, width=STROKE)
    return _at(start, u, n, length / 2, 0.0)


def capacitor(
    c: Canvas, start: Point, end: Point, *, color: str = INK, plates: Plates = CIRCUIT_PLATES,
) -> Point:
    """Condensador entre dos puntos: dos placas perpendiculares a la línea, en su centro."""
    length, u, n = _along(start, end)
    mid = length / 2
    for s in (mid - plates.gap / 2, mid + plates.gap / 2):
        c.line([_at(start, u, n, s, -plates.half), _at(start, u, n, s, plates.half)],
               color=color, width=STROKE)
    c.line([start, _at(start, u, n, mid - plates.gap / 2, 0.0)], color=color,
           width=plates.lead_width)
    c.line([_at(start, u, n, mid + plates.gap / 2, 0.0), end], color=color,
           width=plates.lead_width)
    return _at(start, u, n, mid, 0.0)


def coil(c: Canvas, start: Point, end: Point, *, color: str = INK, bulge: float = 1.0) -> Point:
    """Bobina como semicírculos entre dos puntos; `bulge` negativo los pone del otro lado."""
    length, u, n = _along(start, end)
    radius = length / (2 * COIL_BUMPS)
    d = [f"M {start[0]:.2f} {start[1]:.2f}"]
    sweep = 1 if bulge > 0 else 0
    for k in range(COIL_BUMPS):
        x, y = _at(start, u, n, 2 * radius * (k + 1), 0.0)
        d.append(f"A {radius:.2f} {radius:.2f} 0 0 {sweep} {x:.2f} {y:.2f}")
    c.path(" ".join(d), stroke=color, width=STROKE)
    return _at(start, u, n, length / 2, 0.0)


def meter(c: Canvas, x: float, y: float, letter: str) -> None:
    """Aparato de medida: círculo con su letra (V, A)."""
    c.circle(x, y, METER_R, fill=BG, stroke=INK)
    c.text(x, y, letter)


def wire(c: Canvas, points: Sequence[Point], *, width: float = THIN) -> None:
    c.line(points, color=INK, width=width)


__all__ = [
    "CIRCUIT_PLATES", "LABEL_GAP", "METER_R", "NETWORK_PLATES", "Plates", "capacitor", "coil",
    "field_marks", "label", "meter", "resistor", "wire",
]
