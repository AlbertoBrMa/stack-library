"""Piezas de las gráficas de la parte IV de *Probabilidad* (capítulos 17, 18, 19 y 21).

- `log_log`: puntos (x, y) pasados a exponentes en los dos ejes (`la_logplot.exponent`), para
  las gráficas logarítmicas de espectros y de la desviación de Allan;
- `thinned`: los puntos de una curva muy densa, separados al menos un paso en x, para que el SVG
  no lleve miles de vértices que no se ven;
- `collinear_free`: una polilínea sin los vértices intermedios de los tramos rectos (los paseos
  de ±1 suben o bajan varios pasos seguidos con la misma pendiente);
- `side_histogram`: un histograma de densidad tumbado, con los valores en el eje vertical y la
  densidad en el horizontal, para ponerlo al lado de unas trayectorias;
- `bands`: dos franjas simétricas alrededor de cero (una y dos o tres desviaciones típicas).
"""

import itertools
from collections.abc import Iterable, Sequence
from typing import Final

from figures.inst_plot import fill_area
from figures.la_logplot import exponent
from figures.plot_axes import Plot
from figures.prob_plot import density_heights
from figures.style import ACCENT, BLUE_BG, THIN, Tone
from figures.svg import Canvas

OUTER_OPACITY: Final = 0.45


def log_log(points: Iterable[tuple[float, float]]) -> list[tuple[float, float]]:
    """(log10 x, log10 y) redondeados, para una gráfica lineal en los exponentes."""
    return [(exponent(x), exponent(y)) for x, y in points]


def thinned(points: Sequence[tuple[float, float]], step: float) -> list[tuple[float, float]]:
    """Los puntos cuya x dista al menos `step` de la del último conservado (y siempre el último)."""
    if not points:
        return []
    kept = [points[0]]
    for p in points[1:-1]:
        if p[0] - kept[-1][0] >= step:
            kept.append(p)
    if len(points) > 1:
        kept.append(points[-1])
    return kept


def collinear_free(points: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    """La polilínea sin los vértices que siguen recto (mismo sentido): se dibuja igual."""
    kept = list(points[:1])
    for here, after in itertools.pairwise(points[1:]):
        before = kept[-1]
        dx1, dy1 = here[0] - before[0], here[1] - before[1]
        dx2, dy2 = after[0] - here[0], after[1] - here[1]
        if dx1 * dy2 != dy1 * dx2 or dx1 * dx2 + dy1 * dy2 <= 0:
            kept.append(here)
    if len(points) > 1:
        kept.append(points[-1])
    return kept


def side_histogram(
    ax: Plot, c: Canvas, values: Sequence[float], bins: int, *, tone: Tone = ACCENT,
) -> None:
    """Histograma de densidad de `values` en `bins` clases del rango vertical, tumbado."""
    edges, heights = density_heights(values, ax.y_range, bins)
    for (lo, hi), h in zip(itertools.pairwise(edges), heights, strict=True):
        if h <= 0:
            continue
        top, bottom = ax.y(hi), ax.y(lo)
        right = ax.x(min(h, max(ax.x_range)))
        c.rect(ax.left, top + THIN / 2, right - ax.left, bottom - top - THIN, tone=tone,
               radius=0, width=THIN)


def bands(c: Canvas, ax: Plot, inner: float, outer: float) -> None:
    """Franjas simétricas alrededor de cero: hasta `outer` translúcida y hasta `inner` llena."""
    x0, x1 = ax.x_range
    for half, opacity in ((outer, OUTER_OPACITY), (inner, None)):
        top = [(x0, half), (x1, half)]
        fill_area(c, ax, top, [(x, -y) for x, y in top], fill=BLUE_BG, opacity=opacity)


__all__ = ["bands", "collinear_free", "log_log", "side_histogram", "thinned"]
