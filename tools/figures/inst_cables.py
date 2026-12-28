"""Cortes de cables y barras de márgenes para *Instalaciones eléctricas y protecciones*.

`insulated_core` dibuja un conductor aislado en corte (haz de hilos y anillo de aislamiento);
`sheathed_cable`, varios conductores aislados dentro de una cubierta. Las medidas se dan en
milímetros y `scale` las pasa a píxeles, para que los cortes conserven las proporciones de las
fichas. `margin_bars` dibuja barras horizontales de «usado frente a admitido» con su límite.
"""

import math
from collections.abc import Sequence
from typing import Final, NamedTuple

from figures.grid_oneline import LABEL, MUTED_CENTERED, NOTE
from figures.style import BG, BLUE, BLUE_BG, INK, MUTE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas

STRAND_RINGS: Final = 3          # anillos de hilos que se dibujan dentro de un conductor
STRAND_FILL: Final = 0.85       # radio de cada hilo dibujado, en radios de su hueco
LIMIT_RISE: Final = 10.0         # px sobre la línea de un límite de su rótulo
VALUE_GAP: Final = 6.0           # px entre una barra y su valor
BAR_HEIGHT: Final = 16.0
MAX_CORES: Final = 5
OVERSHOOT: Final = 1.3       # una barra que se pasa se dibuja como mucho un 30 % más larga
OK_TONE: Final = Tone(BLUE_BG, BLUE)
OVER_TONE: Final = Tone(YEL_BG, YEL)


class TooManyCoresError(ValueError):
    def __init__(self, cores: int) -> None:
        super().__init__(f"un cable se dibuja con 1 a 5 conductores, no con {cores}")


def _strands(c: Canvas, cx: float, cy: float, radius: float) -> None:
    """Hilos de un conductor de clase 5: anillos de círculos pequeños."""
    c.circle(cx, cy, radius, fill=YEL_BG, stroke=YEL)
    strand = radius / (2 * STRAND_RINGS + 1)
    c.circle(cx, cy, strand, fill=YEL)
    for ring in range(1, STRAND_RINGS + 1):
        r = 2 * strand * ring
        count = 6 * ring
        for k in range(count):
            a = 2 * math.pi * k / count
            c.circle(cx + r * math.cos(a), cy + r * math.sin(a), strand * STRAND_FILL, fill=YEL)


def insulated_core(c: Canvas, cx: float, cy: float, conductor_mm: float, insulation_mm: float,
                   scale: float, *, fill: str = BLUE_BG) -> float:
    """Conductor aislado centrado en (cx, cy); devuelve su radio exterior en píxeles."""
    outer = (conductor_mm / 2 + insulation_mm) * scale
    c.circle(cx, cy, outer, fill=fill, stroke=BLUE)
    _strands(c, cx, cy, conductor_mm / 2 * scale)
    return outer


def core_centres(cx: float, cy: float, cores: int, core_radius: float) -> list[tuple[float, float]]:
    """Centros de `cores` conductores aislados en contacto, repartidos alrededor de (cx, cy)."""
    if not 1 <= cores <= MAX_CORES:
        raise TooManyCoresError(cores)
    if cores == 1:
        return [(cx, cy)]
    ring = core_radius / math.sin(math.pi / cores)
    return [(cx + ring * math.cos(-math.pi / 2 + 2 * math.pi * k / cores),
             cy + ring * math.sin(-math.pi / 2 + 2 * math.pi * k / cores)) for k in range(cores)]


def sheathed_cable(c: Canvas, cx: float, cy: float, outer_mm: float, conductor_mm: float,
                   insulation_mm: float, cores: int, scale: float,
                   fills: Sequence[str] = ()) -> list[tuple[float, float]]:
    """Cable con cubierta de `outer_mm` de diámetro y `cores` conductores; devuelve sus centros."""
    c.circle(cx, cy, outer_mm / 2 * scale, fill=BG, stroke=INK)
    core_r = (conductor_mm / 2 + insulation_mm) * scale
    centres = core_centres(cx, cy, cores, core_r)
    for k, (x, y) in enumerate(centres):
        insulated_core(c, x, y, conductor_mm, insulation_mm, scale,
                       fill=fills[k] if k < len(fills) else BLUE_BG)
    return centres


class Bar(NamedTuple):
    """Una barra: rótulo, valor usado, valor admitido y el texto que se escribe al lado."""

    label: str
    used: float
    allowed: float
    note: str = ""


def margin_bars(c: Canvas, x: float, y: float, width: float, bars: Sequence[Bar], *,
                gap: float = 30.0, label_width: float = 120.0) -> float:
    """Barras horizontales de used/allowed: la caja es el admitido; el relleno, lo usado.

    Una barra que se pasa del admitido sale en amarillo y sobresale de su caja. Devuelve la y
    de debajo de la última barra.
    """
    span = width - label_width
    for k, bar in enumerate(bars):
        top = y + k * gap
        c.text(x, top + BAR_HEIGHT / 2, bar.label, LABEL)
        left = x + label_width
        c.rect(left, top, span, BAR_HEIGHT, radius=2)
        ratio = bar.used / bar.allowed
        over = ratio > 1
        length = span * min(ratio, OVERSHOOT)
        c.rect(left, top, length, BAR_HEIGHT, radius=2,
               tone=OVER_TONE if over else OK_TONE, width=THIN)
        if bar.note:
            c.text(left + max(length, span) + VALUE_GAP, top + BAR_HEIGHT / 2, bar.note, NOTE)
    return y + len(bars) * gap


def limit_line(c: Canvas, x: float, top: float, bottom: float, text: str) -> None:
    """Línea vertical discontinua de un límite, con su rótulo encima."""
    c.line([(x, top), (x, bottom)], color=MUTE, dashed=True, width=THIN)
    c.text(x, top - LIMIT_RISE, text, MUTED_CENTERED)


__all__ = ["Bar", "TooManyCoresError", "core_centres", "insulated_core", "limit_line",
           "margin_bars", "sheathed_cable"]
