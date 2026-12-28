"""Piezas de los diagramas de faltas de *Sistemas eléctricos de potencia* (capítulos 13 a 16).

`sequence_network` dibuja una red de secuencia como una caja con sus dos bornes, F (el punto de
falta) arriba y N (la referencia de esa secuencia) abajo, y devuelve los dos puntos para unirlos
con `wire`. `impedance` es una impedancia (rectángulo de la IEC 60617) entre dos puntos en vertical
u horizontal y `voltage_source`, una fuente de tensión; el borne, la tierra y el rayo que marca la
falta son los de `grid_oneline`.
"""

from dataclasses import dataclass
from typing import Final

from figures.grid_oneline import LABEL, LABEL_GAP, TERMINAL_RADIUS, terminal
from figures.style import ACCENT, BG, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, Tone
from figures.svg import Canvas, Point, TextStyle

NET_WIDTH: Final = 150.0        # caja de una red de secuencia
NET_HEIGHT: Final = 64.0
LEAD: Final = 14.0              # px de cable entre la caja y su borne
IMP_LONG: Final = 34.0          # rectángulo de una impedancia, a lo largo y a lo ancho
IMP_SHORT: Final = 12.0
SOURCE_RADIUS: Final = 14.0
TITLE: Final = TextStyle(anchor="middle", color=INK)
DETAIL: Final = TextStyle(anchor="middle", size=SMALL_SIZE, color=MUTE)


@dataclass(frozen=True)
class Terminals:
    """Los dos bornes de una red de secuencia, ya dibujados."""

    fault: Point
    neutral: Point


def sequence_network(
    c: Canvas, x: float, y: float, title: str, detail: str, *,
    index: str, accent: bool = False, width: float = NET_WIDTH,
) -> Terminals:
    """Caja de una red de secuencia con (x, y) arriba a la izquierda y sus bornes F e N.

    `index` es el subíndice de los bornes («1», «2», «0»): quedan como F1 y N1.
    """
    tone: Tone = ACCENT if accent else PLAIN
    c.rect(x, y, width, NET_HEIGHT, tone=tone)
    c.text(x + width / 2, y + NET_HEIGHT / 2 - 10, title, TITLE)
    c.text(x + width / 2, y + NET_HEIGHT / 2 + 12, detail, DETAIL)
    mid = x + width / 2
    top, bottom = y - LEAD, y + NET_HEIGHT + LEAD
    c.line([(mid, y), (mid, top + TERMINAL_RADIUS)])
    c.line([(mid, y + NET_HEIGHT), (mid, bottom - TERMINAL_RADIUS)])
    fault = terminal(c, mid, top, f"F{index}", side="right")
    neutral = terminal(c, mid, bottom, f"N{index}", side="right")
    return Terminals(fault, neutral)


def wire(c: Canvas, points: list[Point], *, accent: bool = False) -> None:
    """Conexión entre bornes (en azul si es el camino de la corriente de falta)."""
    c.line(points, color=BLUE if accent else INK)


def impedance(c: Canvas, start: Point, end: Point, label: str = "") -> None:
    """Impedancia entre dos puntos alineados en vertical u horizontal, con rótulo al lado."""
    (x1, y1), (x2, y2) = start, end
    vertical = abs(x2 - x1) < abs(y2 - y1)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    if vertical:
        w, h = IMP_SHORT, IMP_LONG
        c.line([start, (mx, my - h / 2)])
        c.line([(mx, my + h / 2), end])
        at, anchor = (mx + w / 2 + LABEL_GAP, my), "start"
    else:
        w, h = IMP_LONG, IMP_SHORT
        c.line([start, (mx - w / 2, my)])
        c.line([(mx + w / 2, my), end])
        at, anchor = (mx, my - h / 2 - LABEL_GAP - 2), "middle"
    c.rect(mx - w / 2, my - h / 2, w, h, radius=1)
    if label:
        c.text(*at, label, TextStyle(anchor=anchor, size=SMALL_SIZE, color=INK))


def voltage_source(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Fuente de tensión vertical colgada de (x, y), «+» arriba; devuelve el punto de abajo."""
    r = SOURCE_RADIUS
    c.circle(x, y + r, r, fill=BG, stroke=INK)
    c.text(x, y + r * 0.55, "+", DETAIL)
    c.text(x, y + r * 1.45, "\N{MINUS SIGN}", DETAIL)
    if label:
        c.text(x + r + LABEL_GAP, y + r, label, LABEL)
    return (x, y + 2 * r)


__all__ = [
    "LEAD",
    "NET_HEIGHT",
    "NET_WIDTH",
    "Terminals",
    "impedance",
    "sequence_network",
    "voltage_source",
    "wire",
]
