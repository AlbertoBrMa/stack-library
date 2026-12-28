"""Rellenos de gráfica para *Instalaciones eléctricas y protecciones*.

- `fill_area`: el área entre dos curvas dadas por sus puntos (las bandas de disparo de las
  gráficas tiempo-corriente, los balances de energía), recortada al rango vertical de los ejes;
- `level_band`: una franja horizontal de lado a lado de la gráfica (un margen de tensión).

Las franjas verticales están en `grid_renewables.shade`.
"""

from collections.abc import Sequence
from typing import Final

from figures.plot_axes import Plot
from figures.style import Tone
from figures.svg import Canvas

type Curve = Sequence[tuple[float, float]]

BAND_OPACITY: Final = 0.35


def fill_area(
    c: Canvas, ax: Plot, top: Curve, bottom: Curve, *, fill: str, opacity: float | None = None,
) -> None:
    """Polígono que recorre `top` y vuelve por `bottom` al revés (en unidades de los datos)."""
    lo, hi = ax.y_range
    outline = [*top, *reversed(bottom)]
    c.polygon([ax.px(x, min(max(y, lo), hi)) for x, y in outline], fill=fill, opacity=opacity)


def level_band(c: Canvas, ax: Plot, y0: float, y1: float, fill: str) -> None:
    """Franja horizontal entre y0 e y1 (unidades de los datos), sin borde."""
    upper, lower = sorted((ax.y(y0), ax.y(y1)))
    c.rect(ax.left, upper, ax.width, lower - upper, tone=Tone(fill, fill), radius=0, width=0)


__all__ = ["BAND_OPACITY", "Curve", "fill_area", "level_band"]
