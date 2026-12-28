"""Circuitos equivalentes de líneas y transformadores para *Sistemas eléctricos de potencia*.

Las piezas son las de los modelos en π de los capítulos 6 a 8: elementos en serie (una caja
horizontal con su rótulo encima) y elementos en paralelo (una caja vertical que baja a tierra);
el borne y la tierra son los de `grid_oneline`. `pi_section` junta las piezas en el modelo en π
completo y devuelve los puntos de los dos bornes para seguir dibujando.
"""

from dataclasses import dataclass
from typing import Final

from figures.grid_oneline import CENTERED, LABEL_GAP, TERMINAL_RADIUS, ground, terminal
from figures.style import INK, PLAIN, SMALL_SIZE, STROKE, Tone
from figures.svg import Canvas, Point, TextStyle

SERIES_W: Final = 70.0           # caja de un elemento en serie, en horizontal
SERIES_H: Final = 22.0
SHUNT_W: Final = 20.0            # caja de un elemento en paralelo, en vertical
SHUNT_H: Final = 44.0


def series(
    c: Canvas, x1: float, x2: float, y: float, label: str = "", *, tone: Tone = PLAIN,
) -> None:
    """Elemento en serie: caja centrada entre x1 y x2, unida a los dos extremos, rótulo encima."""
    mid = (x1 + x2) / 2
    left, right = mid - SERIES_W / 2, mid + SERIES_W / 2
    c.line([(x1, y), (left, y)])
    c.line([(right, y), (x2, y)])
    c.rect(left, y - SERIES_H / 2, SERIES_W, SERIES_H, tone=tone, radius=2, width=STROKE)
    if label:
        c.text(mid, y - SERIES_H / 2 - LABEL_GAP - 2, label, CENTERED)


def shunt(
    c: Canvas, x: float, y_top: float, y_ground: float, label: str = "", *,
    tone: Tone = PLAIN, label_left: bool = False,
) -> None:
    """Elemento en paralelo: caja vertical de y_top a la tierra en y_ground, rótulo al lado."""
    mid = (y_top + y_ground) / 2
    top, bottom = mid - SHUNT_H / 2, mid + SHUNT_H / 2
    c.line([(x, y_top), (x, top)])
    c.line([(x, bottom), (x, y_ground)])
    c.rect(x - SHUNT_W / 2, top, SHUNT_W, SHUNT_H, tone=tone, radius=2, width=STROKE)
    ground(c, x, y_ground)
    if label:
        dx = -(SHUNT_W / 2 + LABEL_GAP) if label_left else SHUNT_W / 2 + LABEL_GAP
        anchor = "end" if label_left else "start"
        c.text(x + dx, mid, label, TextStyle(size=SMALL_SIZE, color=INK, anchor=anchor))


@dataclass(frozen=True)
class PiLabels:
    """Rótulos de un modelo en π: el elemento en serie, los dos en paralelo y los bornes."""

    series: str
    left_shunt: str = ""
    right_shunt: str = ""
    left_terminal: str = ""
    right_terminal: str = ""


def pi_section(
    c: Canvas, x1: float, x2: float, y: float, depth: float, labels: PiLabels, *,
    tone: Tone = PLAIN, shunt_inset: float = 30.0,
) -> tuple[Point, Point]:
    """Modelo en π entre los bornes (x1, y) y (x2, y); las tierras quedan `depth` más abajo.

    Sin rótulo en una rama en paralelo, esa rama no se dibuja (el π de un transformador sin
    pérdidas en el hierro, por ejemplo, puede tenerlas o no según la toma).
    """
    a = terminal(c, x1, y, labels.left_terminal)
    b = terminal(c, x2, y, labels.right_terminal)
    xl, xr = x1 + shunt_inset, x2 - shunt_inset
    c.line([(x1 + TERMINAL_RADIUS, y), (xl, y)])
    c.line([(xr, y), (x2 - TERMINAL_RADIUS, y)])
    series(c, xl, xr, y, labels.series, tone=tone)
    if labels.left_shunt:
        shunt(c, xl, y, y + depth, labels.left_shunt, tone=tone, label_left=False)
    if labels.right_shunt:
        shunt(c, xr, y, y + depth, labels.right_shunt, tone=tone, label_left=True)
    return a, b


__all__ = ["PiLabels", "pi_section", "series", "shunt"]
