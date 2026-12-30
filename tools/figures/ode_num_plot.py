"""Marcas comunes de las figuras de la parte IV de *Ecuaciones diferenciales* (capítulos 15-19).

- `cross`: aspa en un punto de los datos (pasos rechazados, puntos que fallan);
- `log_steps`: los pasos (t, h) con h pasado a exponente (`la_logplot.exponent`), para dibujar el
  paso en una escala logarítmica que no depende de la libm.
"""

from collections.abc import Iterable
from typing import Final

from figures.la_logplot import exponent
from figures.plot_axes import Plot
from figures.style import YEL
from figures.svg import Canvas

CROSS_PX: Final = 4.0


def cross(c: Canvas, plot: Plot, x: float, y: float, *, color: str = YEL) -> None:
    """Aspa de 2·CROSS_PX píxeles centrada en (x, y)."""
    px, py = plot.px(x, y)
    for dx in (-CROSS_PX, CROSS_PX):
        c.line([(px - dx, py - CROSS_PX), (px + dx, py + CROSS_PX)], color=color)


def log_steps(steps: Iterable[tuple[float, float]]) -> list[tuple[float, float]]:
    """(t, log10 h) de cada paso (t, h)."""
    return [(t, exponent(h)) for t, h in steps]


__all__ = ["CROSS_PX", "cross", "log_steps"]
