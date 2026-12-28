"""Diagramas fasoriales: fasores encadenados dibujados a escala sobre un `Canvas`.

El eje real va hacia la derecha y el imaginario hacia arriba. Un `Phasor` puede empezar donde
acaba otro (`tail`), para sumar caídas de tensión como E = V + jX·I; `PhasorFrame` fija el origen
en píxeles y la escala, y `draw_phasors` dibuja cada fasor con su rótulo, junto a la punta o
desplazado del punto medio. `angle_arc` marca un ángulo y `reference_axis`, el eje de referencia.
"""

import cmath
import math
from collections.abc import Sequence
from dataclasses import dataclass

from figures.arrows import Anchor, Look, labelled_arrow
from figures.style import INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, Point, TextStyle

LABEL_GAP = 12.0          # px entre la punta y el rótulo
SIDEWAYS = 0.3            # coseno a partir del cual el rótulo se alinea a un lado y no centrado
ARC_STEPS_PER_RAD = 20    # tramos rectos por radián de un arco de ángulo
ARC_LABEL_GAP = 14.0      # px entre el arco y su rótulo
AXIS_LABEL_GAP = 6.0      # px entre el final del eje de referencia y su rótulo


@dataclass(frozen=True)
class Phasor:
    """Flecha de `tail` a `tail + value`, en unidades del diagrama (la escala la pone el marco).

    El rótulo va junto a la punta: alrededor de ella con `label_angle` (en grados, 0 a la derecha
    y 90 arriba) o, sin él, en la dirección de la flecha. Con `label_at` va en cambio desplazado
    esos píxeles del punto medio de la flecha, centrado.
    """

    value: complex
    label: str
    tail: complex = 0j
    color: str = INK
    dashed: bool = False
    label_angle: float | None = None
    label_at: Point | None = None

    @property
    def tip(self) -> complex:
        return self.tail + self.value


def to_px(origin: Point, scale: float, z: complex) -> Point:
    """Punto del plano complejo en píxeles: la parte imaginaria hacia arriba."""
    return origin[0] + z.real * scale, origin[1] - z.imag * scale


@dataclass(frozen=True)
class PhasorFrame:
    """Origen en píxeles y escala (píxeles por unidad) de un diagrama fasorial."""

    origin: Point
    scale: float

    def px(self, z: complex) -> Point:
        return to_px(self.origin, self.scale, z)


def _label_spot(p: Phasor, start: Point, end: Point) -> tuple[Point, Anchor]:
    if p.label_at is not None:
        mid = (start[0] + end[0]) / 2 + p.label_at[0], (start[1] + end[1]) / 2 + p.label_at[1]
        return mid, "middle"
    angle = math.degrees(cmath.phase(p.value)) if p.label_angle is None else p.label_angle
    dx, dy = math.cos(math.radians(angle)), -math.sin(math.radians(angle))
    anchor: Anchor = "start" if dx > SIDEWAYS else "end" if dx < -SIDEWAYS else "middle"
    return (end[0] + dx * LABEL_GAP, end[1] + dy * LABEL_GAP), anchor


def draw_phasors(c: Canvas, frame: PhasorFrame, items: Sequence[Phasor]) -> None:
    """Dibuja cada fasor como una flecha con su rótulo; los de longitud nula no se dibujan."""
    for p in items:
        start, end = frame.px(p.tail), frame.px(p.tip)
        at, anchor = _label_spot(p, start, end)
        look = Look(color=p.color, dashed=p.dashed, anchor=anchor)
        labelled_arrow(c, start, end, p.label, at, look)


def angle_arc(
    c: Canvas, frame: PhasorFrame, radius: float, start: float, stop: float, label: str
) -> None:
    """Arco de `start` a `stop` (radianes, sentido antihorario) alrededor del origen, con rótulo."""
    steps = max(2, int(abs(stop - start) * ARC_STEPS_PER_RAD))
    pts = [
        frame.px(radius / frame.scale * complex(math.cos(t), math.sin(t)))
        for t in (start + (stop - start) * k / steps for k in range(steps + 1))
    ]
    c.line(pts, color=MUTE)
    mid = (start + stop) / 2
    tip = frame.px((radius + ARC_LABEL_GAP) / frame.scale * complex(math.cos(mid), math.sin(mid)))
    c.text(*tip, label, TextStyle(size=SMALL_SIZE, color=MUTE))


def reference_axis(c: Canvas, origin: Point, length: float, label: str = "") -> None:
    """Eje de referencia horizontal y discontinuo que sale del origen."""
    c.line([origin, (origin[0] + length, origin[1])], color=MUTE, width=THIN, dashed=True)
    if label:
        style = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
        c.text(origin[0] + length + AXIS_LABEL_GAP, origin[1], label, style)


__all__ = [
    "ARC_LABEL_GAP",
    "LABEL_GAP",
    "Phasor",
    "PhasorFrame",
    "angle_arc",
    "draw_phasors",
    "reference_axis",
    "to_px",
]
