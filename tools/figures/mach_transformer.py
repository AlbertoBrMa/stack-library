"""Piezas de figura para el transformador de *Máquinas eléctricas*: núcleos y devanados.

`core` dibuja un núcleo de chapas visto de frente, con dos o tres columnas, y devuelve el centro
de cada columna para colocar encima los devanados con `winding`. Los diagramas fasoriales están
en `figures.phasor`.
"""

import itertools

from figures.mach_magnetic import CORE, turn_lines
from figures.style import BLUE, INK, PLAIN, SMALL_SIZE, Tone
from figures.svg import Canvas, Point, TextStyle

CORE_RADIUS = 4       # radio de las esquinas del núcleo
WINDING_RADIUS = 3    # radio de las esquinas del devanado
TURN_PITCH = 7        # px de altura por espira dibujada
MIN_TURNS = 2
TURN_INSET = 2        # px entre el borde del devanado y los extremos de cada raya
LABEL_DROP = 14       # px entre el pie del devanado y su rótulo
WINDOW: Tone = Tone(PLAIN.fill, BLUE)


class CoreLegsError(ValueError):
    def __init__(self, legs: int) -> None:
        super().__init__(f"un núcleo dibujado tiene 2 o 3 columnas, no {legs}")


def core(c: Canvas, x: float, y: float, w: float, h: float, legs: int, leg: float) -> list[Point]:
    """Núcleo de `legs` columnas de ancho `leg` en el rectángulo dado; devuelve sus centros."""
    if legs not in (2, 3):
        raise CoreLegsError(legs)
    c.rect(x, y, w, h, tone=CORE, radius=CORE_RADIUS)
    centers = [x + leg / 2 + k * (w - leg) / (legs - 1) for k in range(legs)]
    for left, right in itertools.pairwise(centers):
        c.rect(left + leg / 2, y + leg, right - left - leg, h - 2 * leg, tone=WINDOW)
    return [(cx, y + h / 2) for cx in centers]


def winding(
    c: Canvas, center: Point, w: float, h: float, label: str, *, tone: Tone = PLAIN,
) -> None:
    """Devanado alrededor de una columna: un rectángulo rayado con el rótulo debajo."""
    x, y = center[0] - w / 2, center[1] - h / 2
    c.rect(x, y, w, h, tone=tone, radius=WINDING_RADIUS)
    turns = max(MIN_TURNS, int(h // TURN_PITCH))

    def at(along: float, across: float) -> Point:
        return center[0] + across, along

    turn_lines(c, at, (y, h), w / 2 - TURN_INSET, turns, tone.stroke)
    c.text(center[0], y + h + LABEL_DROP, label, TextStyle(size=SMALL_SIZE, color=INK))


__all__ = ["CORE", "CoreLegsError", "core", "winding"]
