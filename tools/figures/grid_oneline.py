"""Símbolos de esquema unifilar para *Sistemas eléctricos de potencia*.

Cada símbolo se dibuja en vertical: entra por arriba y, si deja algo que conectar, devuelve el
punto de salida de abajo (el transformador también admite la horizontal: entra por la izquierda y
sale por la derecha). Las barras son horizontales y devuelven el punto de conexión que se les
pide. Los símbolos siguen la forma habitual de la IEC 60617 (generador con «~», transformador de
dos círculos, interruptor como cuadrado pequeño, tierra de tres rayas), simplificada para leerse
a 14 px. Aquí están también las piezas comunes a los circuitos equivalentes: el borne, la tierra
y el rayo que marca una falta.
"""

import math
from collections.abc import Sequence
from typing import Final, Literal

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, STROKE, THIN, Tone
from figures.svg import Canvas, Point, TextStyle

BUS_WIDTH: Final = 5.0          # grosor de una barra
GEN_RADIUS: Final = 16.0
TRAFO_RADIUS: Final = 13.0      # radio de cada círculo del transformador
TRAFO_OVERLAP: Final = 0.55     # separación entre centros, en radios (menos de 2: se solapan)
BREAKER_SIDE: Final = 10.0
LOAD_LENGTH: Final = 30.0       # largo de la flecha de una carga
GRID_SIDE: Final = 30.0         # lado del cuadro de la red exterior
GRID_HATCH: Final = 3           # rayas del cuadro de la red exterior
INVERTER_SIDE: Final = 30.0
INVERTER_MARK: Final = 0.25     # «=» y «~» del inversor: ancho, en lados del cuadro
INVERTER_DC_GAP: Final = 0.4    # separación entre las dos rayas del «=», en anchos del «=»
LABEL_GAP: Final = 8.0          # px entre un símbolo y su rótulo
SINE_STEPS: Final = 16          # tramos de cada «~»
SINE_HALF_WIDTH: Final = 0.55   # semiancho del «~» del generador, en radios
SINE_AMPLITUDE: Final = 0.25    # amplitud del «~» del generador, en radios
TERMINAL_RADIUS: Final = 4.0
GROUND_WIDTHS: Final = (22.0, 14.0, 6.0)   # rayas de la tierra, de arriba abajo
GROUND_STEP: Final = 4.0        # separación entre las rayas de la tierra
FAULT_SIZE: Final = 14.0        # alto del rayo de una falta
FAULT_WIDTH: Final = STROKE + 0.5
# Rayo de la falta en unidades de FAULT_SIZE desde la punta, y su cabeza en px desde la punta.
FAULT_BOLT: Final = ((0.55, -1.0), (0.1, -0.45), (0.45, -0.45), (0.0, 0.0))
FAULT_HEAD: Final = ((0.0, 0.0), (1.5, -6.0), (5.5, -3.5))
LABEL: Final = TextStyle(size=SMALL_SIZE, anchor="start", color=INK)
ACCENT_LABEL: Final = TextStyle(size=SMALL_SIZE, anchor="start", color=BLUE)
CENTERED: Final = TextStyle(size=SMALL_SIZE, color=INK)
NOTE: Final = TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE)
MUTED_CENTERED: Final = TextStyle(size=SMALL_SIZE, color=MUTE)

type LabelSide = Literal["above", "below", "right"]


def side_label(c: Canvas, x: float, y: float, text: str, *, accent: bool = False) -> None:
    if text:
        c.text(x, y, text, ACCENT_LABEL if accent else LABEL)


def sine(
    c: Canvas, cx: float, cy: float, half: float, amp: float, *, steps: int = SINE_STEPS,
) -> None:
    """Un periodo de senoide de 2·half de ancho y amplitud amp, centrado en (cx, cy)."""
    c.line([
        (cx - half + 2 * half * k / steps, cy - amp * math.sin(2 * math.pi * k / steps))
        for k in range(steps + 1)
    ])


def bus(
    c: Canvas, x1: float, x2: float, y: float, label: str = "", *, accent: bool = False,
) -> None:
    """Barra horizontal de x1 a x2 con su rótulo a la izquierda, encima."""
    c.line([(x1, y), (x2, y)], color=BLUE if accent else INK, width=BUS_WIDTH)
    side_label(c, x1, y - 2 * LABEL_GAP, label, accent=accent)


def generator(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Generador síncrono: círculo con «~», colgado de (x, y); devuelve el punto de arriba."""
    cy = y + GEN_RADIUS
    c.circle(x, cy, GEN_RADIUS, fill="none", stroke=INK)
    sine(c, x, cy, GEN_RADIUS * SINE_HALF_WIDTH, GEN_RADIUS * SINE_AMPLITUDE)
    side_label(c, x + GEN_RADIUS + LABEL_GAP, cy, label)
    return (x, y)


def transformer_length(radius: float = TRAFO_RADIUS) -> float:
    """Largo del transformador de borde a borde, en la dirección de sus dos círculos."""
    return 2 * radius + 2 * radius * TRAFO_OVERLAP


def transformer(
    c: Canvas, x: float, y: float, label: str = "", *,
    horizontal: bool = False, radius: float = TRAFO_RADIUS,
) -> Point:
    """Transformador de dos devanados entre (x, y) y el punto que devuelve.

    En vertical baja desde (x, y), con el rótulo a la derecha; en horizontal va hacia la derecha,
    con el rótulo centrado encima.
    """
    gap = radius * TRAFO_OVERLAP * 2
    if horizontal:
        first = x + radius
        c.circle(first, y, radius, fill="none", stroke=INK)
        c.circle(first + gap, y, radius, fill="none", stroke=INK)
        if label:
            c.text(first + gap / 2, y - radius - 1.5 * LABEL_GAP, label, CENTERED)
        return (x + transformer_length(radius), y)
    top = y + radius
    c.circle(x, top, radius, fill="none", stroke=INK)
    c.circle(x, top + gap, radius, fill="none", stroke=INK)
    side_label(c, x + radius + LABEL_GAP, top + gap / 2, label)
    return (x, y + transformer_length(radius))


def breaker(c: Canvas, x: float, y: float, *, closed: bool = True) -> Point:
    """Interruptor: cuadrado relleno si está cerrado, hueco si está abierto."""
    side = BREAKER_SIDE
    c.rect(x - side / 2, y, side, side, radius=1, tone=Tone(INK if closed else BG, INK))
    return (x, y + side)


def load(c: Canvas, x: float, y: float, label: str = "") -> None:
    """Carga: flecha hacia abajo desde (x, y)."""
    c.arrow([(x, y), (x, y + LOAD_LENGTH)])
    side_label(c, x + LABEL_GAP, y + LOAD_LENGTH / 2, label)


def grid(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Red exterior (equivalente de la red aguas arriba): cuadro rayado encima de (x, y)."""
    side = GRID_SIDE
    left, top = x - side / 2, y - side
    c.rect(left, top, side, side, radius=1)
    for k in range(1, GRID_HATCH + 1):
        d = side * k / (GRID_HATCH + 1)
        c.line([(left, top + d), (left + d, top)], color=MUTE, width=THIN)
        c.line([(left + d, top + side), (left + side, top + d)], color=MUTE, width=THIN)
    side_label(c, x + side / 2 + LABEL_GAP, y - side / 2, label)
    return (x, y)


def inverter(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Inversor (convertidor continua-alterna): cuadro con la diagonal, «=» arriba y «~» abajo.

    Cuelga de (x, y) como el generador; devuelve el punto de arriba.
    """
    side = INVERTER_SIDE
    left = x - side / 2
    c.rect(left, y, side, side, radius=1)
    c.line([(left, y + side), (left + side, y)])
    mark = side * INVERTER_MARK
    for dy in (0.0, mark * INVERTER_DC_GAP):
        c.line([(left + mark / 2, y + mark + dy), (left + 3 * mark / 2, y + mark + dy)])
    sine(c, left + side - 1.5 * mark, y + side - mark, mark / 2, mark / 3)
    side_label(c, x + side / 2 + LABEL_GAP, y + side / 2, label)
    return (x, y)


def feeder(c: Canvas, start: Point, end: Point, label: str = "") -> None:
    """Línea o cable entre dos puntos, con su rótulo junto al punto medio."""
    c.line([start, end])
    mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
    side_label(c, mx + LABEL_GAP, my, label)


def terminal(
    c: Canvas, x: float, y: float, label: str = "", *,
    side: LabelSide = "above", radius: float = TERMINAL_RADIUS, fill: str = BG,
) -> Point:
    """Borne: círculo hueco (relleno del fondo) con su rótulo encima, debajo o a la derecha."""
    c.circle(x, y, radius, fill=fill, stroke=INK)
    if label and side == "right":
        c.text(x + radius + LABEL_GAP / 2, y, label, LABEL)
    elif label:
        c.text(x, y + (-2 if side == "above" else 2) * LABEL_GAP, label, CENTERED)
    return (x, y)


def ground(c: Canvas, x: float, y: float) -> None:
    """Tierra colgada de (x, y): tres rayas horizontales cada vez más cortas, la primera en y."""
    for k, w in enumerate(GROUND_WIDTHS):
        yy = y + k * GROUND_STEP
        c.line([(x - w / 2, yy), (x + w / 2, yy)])


def _offset(x: float, y: float, points: Sequence[Point], scale: float) -> list[Point]:
    return [(x + dx * scale, y + dy * scale) for dx, dy in points]


def fault_mark(c: Canvas, x: float, y: float, label: str = "", *, color: str = BLUE) -> None:
    """Rayo de una falta con la punta en (x, y), que baja desde arriba a la derecha."""
    c.line(_offset(x, y, FAULT_BOLT, FAULT_SIZE), color=color, width=FAULT_WIDTH)
    c.polygon(_offset(x, y, FAULT_HEAD, 1.0), fill=color)
    if label:
        top_x, top_y = _offset(x, y, FAULT_BOLT[:1], FAULT_SIZE)[0]
        c.text(top_x + LABEL_GAP / 2, top_y, label,
               TextStyle(size=SMALL_SIZE, anchor="start", color=color))


__all__ = [
    "ACCENT_LABEL", "BREAKER_SIDE", "BUS_WIDTH", "CENTERED", "FAULT_BOLT", "FAULT_SIZE",
    "GEN_RADIUS", "GROUND_STEP", "GROUND_WIDTHS", "INVERTER_SIDE", "LABEL", "LABEL_GAP",
    "LOAD_LENGTH", "MUTED_CENTERED", "NOTE", "SINE_STEPS", "TERMINAL_RADIUS", "TRAFO_OVERLAP",
    "TRAFO_RADIUS", "LabelSide", "breaker", "bus", "fault_mark", "feeder", "generator", "grid",
    "ground", "inverter", "load", "side_label", "sine", "terminal", "transformer",
    "transformer_length"
]
