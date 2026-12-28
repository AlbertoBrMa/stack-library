"""Aparamenta de baja tensión para esquemas unifilares de *Instalaciones eléctricas y protecciones*.

Como en `grid_oneline`, cada aparato se dibuja en vertical: entra por (x, y), arriba, y devuelve
el punto de salida de abajo. Las formas siguen la idea de la IEC 60617 simplificada para leerse a
14 px: el interruptor es un contacto abierto en diagonal; el automático le añade la cruz de
disparo; el diferencial, el toroide que abraza el conductor; el fusible, un rectángulo atravesado
por el conductor; el contador, un cuadro con «kWh»; el protector de sobretensiones, un cuadro con
su tipo. Aquí están también las piezas menudas de los unifilares: el punto de unión, el puente de
tierra discontinuo y el anillo de un transformador de intensidad.
"""

from collections.abc import Sequence
from typing import Final

from figures.grid_oneline import CENTERED, LABEL_GAP, side_label
from figures.grid_protection import CT_RADIUS
from figures.style import INK, MUTE, THIN
from figures.svg import Canvas, Point

LEAD: Final = 8.0              # tramo recto antes y después del contacto
CONTACT_HEIGHT: Final = 20.0   # alto del contacto en diagonal
CONTACT_OPEN: Final = 9.0      # cuánto se separa del eje el extremo móvil del contacto
CONTACT_HINGE: Final = 0.15    # el extremo móvil queda a esta fracción del alto, desde arriba
CROSS: Final = 3.5             # semilado de la cruz del automático
TOROID_RX: Final = 9.0         # semiejes del toroide del diferencial
TOROID_RY: Final = 4.0
FUSE_W: Final = 9.0
FUSE_H: Final = 22.0
FUSE_LENGTH: Final = 2 * LEAD + FUSE_H
METER_SIDE: Final = 32.0
METER_LENGTH: Final = 2 * LEAD + METER_SIDE
JUNCTION_RADIUS: Final = 3.0
SPD_LINE: Final = 14.0         # px entre las líneas de texto del protector


def open_contact(c: Canvas, x: float, top: float) -> Point:
    """Contacto abierto en diagonal desde `top` y su tramo de salida; devuelve la salida."""
    bottom = top + CONTACT_HEIGHT
    c.line([(x, bottom), (x - CONTACT_OPEN, top + CONTACT_HEIGHT * CONTACT_HINGE)])
    c.line([(x, bottom), (x, bottom + LEAD)])
    return (x, bottom + LEAD)


def switch(c: Canvas, x: float, y: float, label: str = "", *, cross: bool = False) -> Point:
    """Interruptor (seccionador sin cruz); con `cross`, el automático. Devuelve la salida."""
    top = y + LEAD
    c.line([(x, y), (x, top)])
    out = open_contact(c, x, top)
    if cross:
        c.line([(x - CROSS, top - CROSS), (x + CROSS, top + CROSS)])
        c.line([(x - CROSS, top + CROSS), (x + CROSS, top - CROSS)])
    side_label(c, x + LABEL_GAP, top + CONTACT_HEIGHT / 2, label)
    return out


def breaker(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Interruptor automático (magnetotérmico): contacto con la cruz de disparo."""
    return switch(c, x, y, label, cross=True)


def rcd(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Diferencial: interruptor con el toroide que abraza el conductor debajo del contacto."""
    out = switch(c, x, y, label)
    c.ellipse(x, out[1] - LEAD / 2, TOROID_RX, TOROID_RY, fill="none", stroke=INK)
    return (x, out[1] + TOROID_RY)


def fuse(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Fusible: rectángulo atravesado por el conductor."""
    c.line([(x, y), (x, y + LEAD)])
    c.rect(x - FUSE_W / 2, y + LEAD, FUSE_W, FUSE_H, radius=1)
    c.line([(x, y + LEAD), (x, y + FUSE_LENGTH)])
    side_label(c, x + FUSE_W / 2 + LABEL_GAP, y + LEAD + FUSE_H / 2, label)
    return (x, y + FUSE_LENGTH)


def meter(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Contador de energía: cuadro con «kWh»."""
    c.line([(x, y), (x, y + LEAD)])
    c.rect(x - METER_SIDE / 2, y + LEAD, METER_SIDE, METER_SIDE, radius=2)
    c.text(x, y + LEAD + METER_SIDE / 2, "kWh", CENTERED)
    c.line([(x, y + LEAD + METER_SIDE), (x, y + METER_LENGTH)])
    side_label(c, x + METER_SIDE / 2 + LABEL_GAP, y + LEAD + METER_SIDE / 2, label)
    return (x, y + METER_LENGTH)


def surge_protector(
    c: Canvas, x: float, y: float, lines: Sequence[str], size: tuple[float, float],
) -> Point:
    """Protector de sobretensiones: cuadro de `size` (ancho, alto) con su texto centrado."""
    w, h = size
    c.rect(x - w / 2, y, w, h, radius=2)
    first = y + h / 2 - (len(lines) - 1) * SPD_LINE / 2
    for k, line in enumerate(lines):
        c.text(x, first + k * SPD_LINE, line, CENTERED)
    return (x, y + h)


def junction(c: Canvas, x: float, y: float) -> None:
    """Punto de unión de dos conductores."""
    c.circle(x, y, JUNCTION_RADIUS, fill=INK)


def bond(c: Canvas, points: Sequence[Point]) -> None:
    """Conductor de protección o de equipotencialidad: línea fina y discontinua."""
    c.line(points, color=MUTE, width=THIN, dashed=True)


def ct_ring(c: Canvas, x: float, y: float) -> None:
    """Anillo de un transformador de intensidad (o de una sonda) centrado en el conductor."""
    c.circle(x, y, CT_RADIUS, fill="none", stroke=INK)


__all__ = ["CONTACT_HEIGHT", "CONTACT_OPEN", "CT_RADIUS", "FUSE_LENGTH", "LEAD", "METER_LENGTH",
           "bond", "breaker", "ct_ring", "fuse", "junction", "meter", "open_contact", "rcd",
           "surge_protector", "switch"]
