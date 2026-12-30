"""Ejes de las gráficas de funciones de *Cálculo*: los de las matemáticas, que pasan por el origen.

Sobre un `plot_axes.Plot`: ejes con flecha que se cruzan en (0, 0), guías discontinuas desde un
punto hasta los ejes y títulos de viñeta. Los puntos, las rectas, las curvas recortadas y las
áreas están en `calc_common`; los rótulos y la leyenda, en `calc_labels`.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from figures.plot_axes import Plot, Tick
from figures.style import INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

ARROW_EXTRA: Final = 12.0      # px que los ejes sobresalen del rectángulo para la flecha
TICK_HALF: Final = 4.0
TICK_TEXT_GAP: Final = 14.0
NAME_GAP: Final = 4.0          # px entre la punta del eje x y su nombre
Y_NAME_GAP: Final = 8.0        # px entre el eje y y su nombre
TITLE_STYLE: Final = TextStyle(anchor="start", color=INK)
TICK_STYLE: Final = TextStyle(size=SMALL_SIZE, color=MUTE)
Y_TICK_STYLE: Final = TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE)
NAME_STYLE: Final = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE, italic=True)


def _clamp(value: float, span: tuple[float, float]) -> float:
    lo, hi = span
    return min(max(value, lo), hi)


@dataclass(frozen=True)
class AxisNames:
    """Nombres de los ejes horizontal y vertical, junto a sus flechas."""

    x: str = "x"
    y: str = "y"


def origin_axes(
    ax: Plot, c: Canvas, x_ticks: Sequence[Tick], y_ticks: Sequence[Tick],
    names: AxisNames = AxisNames(), *, color: str = INK,
) -> None:
    """Ejes que se cruzan en (0, 0), o en el borde del rango si el cero queda fuera."""
    x0, y0 = ax.x(_clamp(0.0, ax.x_range)), ax.y(_clamp(0.0, ax.y_range))
    c.arrow([(ax.left, y0), (ax.right + ARROW_EXTRA, y0)], color=color, width=THIN)
    c.arrow([(x0, ax.bottom), (x0, ax.top - ARROW_EXTRA)], color=color, width=THIN)
    for value, text in x_ticks:
        x = ax.x(value)
        c.line([(x, y0 - TICK_HALF), (x, y0 + TICK_HALF)], color=MUTE, width=THIN)
        c.text(x, y0 + TICK_TEXT_GAP, text, TICK_STYLE)
    for value, text in y_ticks:
        y = ax.y(value)
        c.line([(x0 - TICK_HALF, y), (x0 + TICK_HALF, y)], color=MUTE, width=THIN)
        c.text(x0 - TICK_HALF - 3, y, text, Y_TICK_STYLE)
    c.text(ax.right + ARROW_EXTRA + NAME_GAP, y0, names.x, NAME_STYLE)
    c.text(x0 + Y_NAME_GAP, ax.top - ARROW_EXTRA, names.y, NAME_STYLE)


def guides(ax: Plot, c: Canvas, x: float, y: float, *, color: str = MUTE) -> None:
    """Líneas discontinuas desde el punto (x, y) hasta los dos ejes (los que pasan por el cero)."""
    x0, y0 = _clamp(0.0, ax.x_range), _clamp(0.0, ax.y_range)
    c.line([ax.px(x, y0), ax.px(x, y), ax.px(x0, y)], color=color, width=THIN, dashed=True)


def title(c: Canvas, x: float, y: float, text: str) -> None:
    """Título de una viñeta, alineado a la izquierda."""
    c.text(x, y, text, TITLE_STYLE)


__all__ = ["AxisNames", "guides", "origin_axes", "title"]
