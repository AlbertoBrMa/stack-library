"""Piezas comunes de las figuras de *Probabilidad y procesos aleatorios*.

Las escaleras se dibujan con `rel_stats.steps` y las barras con `rel_stats.bars`; aquí está lo
que les faltaba para comparar datos con modelos:

- `rng`: el generador de la semilla del libro (2026), para que las figuras sean reproducibles;
- `density`: un recuento por clases convertido en densidad (área total 1), para superponerle una
  función de densidad; `density_heights` hace las clases y `density_histogram` las dibuja;
- `normal_pdf`, `normal_cdf`: la normal, redondeada con `ode_plot.steady` para que la figura no
  dependa del último bit de la libm;
- `ecdf`: los puntos de la función de distribución empírica, para `rel_stats.steps`;
- `scatter`: una nube de puntos pequeños, en un solo trazo (`Canvas.dots`);
- `indexed`: los puntos (k, x[k]) de una serie en el tiempo, listos para `Plot.curve`;
- `pmf`: barras finas centradas en los valores enteros de una variable discreta;
- `vline`: una recta vertical de lado a lado de la gráfica (una media, un límite, un umbral).

Los sorteos (`random.gauss`, `expovariate`, `lognormvariate`…) se usan tal cual salen del
generador, en el mismo orden que el código de cada capítulo, y solo se redondea con `steady` lo
que se dibuja o se rotula: así los datos son los del capítulo y el SVG no depende de la libm.
"""

import math
import random
from collections.abc import Iterable, Sequence
from typing import Final

from figures.ode_plot import steady
from figures.plot_axes import Plot
from figures.rel_design import bin_counts
from figures.rel_stats import bars
from figures.style import ACCENT, BLUE, INK, THIN, Tone
from figures.svg import Canvas

SEED: Final = 2026
DOT_R: Final = 1.6
PMF_HALF_WIDTH: Final = 0.3
BAR_GAP: Final = 1.0     # px entre barras vecinas, como `rel_design.histogram`

type Span = tuple[float, float]


class EmptySampleError(ValueError):
    def __init__(self) -> None:
        super().__init__("hace falta al menos un valor")


def rng(seed: int = SEED) -> random.Random:
    """Generador con la semilla del libro: la misma secuencia en 3.14 y 3.15 (Mersenne Twister)."""
    return random.Random(seed)  # noqa: S311 - datos sintéticos reproducibles, no criptografía


def density(counts: Sequence[int], width: float) -> list[float]:
    """Alturas de un histograma de densidad: recuento / (total · ancho de clase)."""
    total = sum(counts)
    if total == 0:
        raise EmptySampleError
    return [k / (total * width) for k in counts]


def density_heights(
    values: Sequence[float], span: Span, bins: int, *, count_outside: bool = False,
) -> tuple[list[float], list[float]]:
    """Bordes y alturas de densidad de `values` en `bins` clases iguales de `span`.

    Con `count_outside`, los valores de fuera cuentan en el total sin dibujarse, para que la
    altura sea comparable con la densidad del modelo aunque la gráfica recorte las colas. Los
    valores se redondean con `steady` antes de clasificarlos: un último bit de la libm no puede
    pasar un valor de una clase a la vecina.
    """
    lo, hi = span
    counts = bin_counts([steady(v) for v in values], lo, hi, bins)
    outside = [len(values) - sum(counts)] if count_outside else []
    width = (hi - lo) / bins
    edges = [lo + k * width for k in range(bins + 1)]
    return edges, density([*counts, *outside], width)[:bins]


def density_histogram(
    ax: Plot, c: Canvas, values: Sequence[float], bins: int, *,
    span: Span | None = None, count_outside: bool = False, tone: Tone = ACCENT,
    scale: float = 1.0,
) -> list[float]:
    """Histograma de densidad en `span` (por defecto, el rango x de la gráfica); sus alturas.

    `scale` multiplica las alturas (por ejemplo, 1000 para dibujar la densidad por mil unidades).
    """
    edges, heights = density_heights(values, span or ax.x_range, bins,
                                     count_outside=count_outside)
    scaled = [h * scale for h in heights]
    bars(c, ax, edges, scaled, tone=tone, gap=BAR_GAP)
    return scaled


def normal_pdf(x: float, mu: float = 0.0, sigma: float = 1.0) -> float:
    z = (x - mu) / sigma
    return steady(math.exp(-z * z / 2) / (sigma * math.sqrt(2 * math.pi)))


def normal_cdf(x: float, mu: float = 0.0, sigma: float = 1.0) -> float:
    return steady(0.5 * (1 + math.erf((x - mu) / (sigma * math.sqrt(2)))))


def ecdf(values: Sequence[float]) -> tuple[list[float], list[float]]:
    """Saltos (valores ordenados) y alturas k/n de la distribución empírica."""
    if not values:
        raise EmptySampleError
    xs = sorted(values)
    n = len(xs)
    return xs, [(k + 1) / n for k in range(n)]


def scatter(
    c: Canvas, plot: Plot, points: Sequence[tuple[float, float]], *,
    color: str = BLUE, radius: float = DOT_R,
) -> None:
    """Puntos pequeños de un color en un solo trazo, redondeados con `steady`.

    Los que caen fuera de la gráfica no se dibujan.
    """
    (x0, x1), (y0, y1) = sorted(plot.x_range), sorted(plot.y_range)
    inside = [plot.px(steady(x), steady(y)) for x, y in points
              if x0 <= x <= x1 and y0 <= y <= y1]
    c.dots(inside, radius, color=color)


def indexed(
    values: Sequence[float], ks: Iterable[int] | None = None, step: float = 1.0,
) -> list[tuple[float, float]]:
    """Los puntos (k·step, values[k]) de una serie, con el valor redondeado con `steady`."""
    return [(k * step, steady(values[k])) for k in (range(len(values)) if ks is None else ks)]


def pmf(
    c: Canvas, plot: Plot, probabilities: Sequence[tuple[int, float]], *,
    color: str = BLUE, half_width: float = PMF_HALF_WIDTH,
) -> None:
    """Una barra por valor k con altura P(X = k), de ancho 2·half_width en unidades del eje x."""
    floor = min(plot.y_range)
    for k, p in probabilities:
        if p <= floor:
            continue
        left, right = plot.x(k - half_width), plot.x(k + half_width)
        top = plot.y(min(p, max(plot.y_range)))
        c.polygon([(left, plot.y(floor)), (left, top), (right, top), (right, plot.y(floor))],
                  fill=color, stroke=color)


def vline(
    ax: Plot, c: Canvas, x: float, *, color: str = INK, dashed: bool = False,
    width: float = THIN,
) -> None:
    """Línea vertical en x, del suelo al techo de la gráfica."""
    lo, hi = ax.y_range
    c.line([ax.px(x, lo), ax.px(x, hi)], color=color, dashed=dashed, width=width)
