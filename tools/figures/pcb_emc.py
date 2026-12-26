"""Piezas comunes de las figuras de la parte IV de «Diseño de placas»: vistas en planta de una
placa (contorno, componentes y cobre). Las gráficas con ejes están en `plot_axes`.
"""

from collections.abc import Sequence

from figures.style import INK, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, Point, TextStyle

COPPER_WIDTH = 5.0
PART_TONE = Tone("var(--bg, #faf8f4)", INK)


def board_outline(c: Canvas, x: float, y: float, w: float, h: float, title: str = "") -> None:
    """Contorno de una placa vista desde arriba, con su título encima."""
    c.rect(x, y, w, h, tone=Tone("none", MUTE), radius=8, width=THIN)
    if title:
        c.text(x, y - 14, title, TextStyle(anchor="start", weight="600"))


def part(c: Canvas, x: float, y: float, w: float, h: float, name: str) -> None:
    """Un componente en planta: caja con su referencia."""
    c.rect(x, y, w, h, tone=PART_TONE, radius=3)
    c.text(x + w / 2, y + h / 2, name, TextStyle(size=SMALL_SIZE, weight="600"))


def copper(c: Canvas, points: Sequence[Point], *, color: str = YEL) -> None:
    """Una pista de cobre gruesa."""
    c.line(points, color=color, width=COPPER_WIDTH)
