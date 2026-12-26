"""Piezas de las figuras de *Diseño de placas*, parte II: cortes del apilado de una placa.

Se dibujan sobre un `svg.Canvas` con los colores y tamaños comunes de `style`; las gráficas con
ejes están en `plot_axes`.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from figures.style import MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

COPPER = Tone(YEL, YEL)
DIELECTRIC = Tone(YEL_BG, MUTE)
LABEL_GAP = 10


@dataclass(frozen=True)
class Layer:
    """Una capa del corte, con su rótulo a la izquierda y su nota a la derecha."""

    name: str
    note: str
    height: float
    copper: bool


def stackup(c: Canvas, x: float, y: float, width: float, layers: Sequence[Layer]) -> list[float]:
    """Dibuja las capas de arriba abajo desde (x, y) y devuelve el centro vertical de cada una."""
    centers: list[float] = []
    top = y
    left = TextStyle(anchor="end", size=SMALL_SIZE)
    right = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    for layer in layers:
        tone = COPPER if layer.copper else DIELECTRIC
        c.rect(x, top, width, layer.height, tone=tone, radius=0, width=THIN)
        middle = top + layer.height / 2
        centers.append(middle)
        if layer.name:
            c.text(x - LABEL_GAP, middle, layer.name, left)
        if layer.note:
            c.text(x + width + LABEL_GAP, middle, layer.note, right)
        top += layer.height
    return centers


__all__ = ["COPPER", "DIELECTRIC", "Layer", "stackup"]
