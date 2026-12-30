"""Ejes logarítmicos que no dependen del último bit de la libm, para *Álgebra lineal*.

`Plot` sabe dibujar ejes logarítmicos, pero pasa cada valor por `math.log10`, y un último bit
distinto en otra máquina puede cambiar una coordenada del SVG. Aquí el eje es lineal en el
exponente: cada valor se convierte en su logaritmo decimal redondeado a `DIGITS` cifras, que es el
mismo en cualquier máquina, y las marcas se rotulan como potencias de diez con
`calc_labels.pow10_label`.

- `exponent` y `log_points`: valores y puntos (x, y) pasados a exponente.
- `log_series`: los errores de un método iterativo, (k, exponente del k-ésimo), hasta que bajan
  del suelo de la gráfica o se anulan; `series_line` los dibuja unidos.
- `rate_line`: la recta de la convergencia prevista, start·ratioᵏ.
"""

import math
from collections.abc import Iterable, Sequence
from fractions import Fraction
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import pow10_label
from figures.plot_axes import Plot, Tick
from figures.style import MUTE, THIN
from figures.svg import Canvas

DIGITS: Final = 6


class NonPositiveError(ValueError):
    def __init__(self, value: float | Fraction) -> None:
        super().__init__(f"un eje logarítmico necesita valores positivos, no {value}")


def exponent(value: float | Fraction) -> float:
    """log10(value) redondeado, para colocar `value` en un eje lineal en el exponente."""
    if value <= 0:
        raise NonPositiveError(value)
    return round(math.log10(value), DIGITS)


def log_points(points: Iterable[tuple[float, float]]) -> list[tuple[float, float]]:
    """Los puntos (x, y) con la y pasada a exponente."""
    return [(x, exponent(y)) for x, y in points]


def log_series(values: Sequence[float], floor: int) -> list[tuple[float, float]]:
    """(k, exponente del valor k) mientras el valor no baje de 10^floor (ni sea cero)."""
    points = []
    for k, value in enumerate(values):
        if value <= 0 or math.log10(value) < floor:
            break
        points.append((float(k), exponent(value)))
    return points


def series_line(ax: Plot, c: Canvas, values: Sequence[float], floor: int, *, color: str) -> None:
    """`log_series` como puntos unidos en la gráfica de exponentes `ax`."""
    dots(ax, c, log_series(values, floor), color=color, joined=True)


def decade_ticks(exponents: Iterable[int]) -> list[Tick]:
    """Marcas en los exponentes enteros dados, rotuladas 10ᵏ («1» para el cero)."""
    return [(float(k), pow10_label(k)) for k in exponents]


def rate_line(ax: Plot, c: Canvas, start: float, ratio: float, span: tuple[float, float]) -> None:
    """Recta discontinua de start·ratioᵏ entre k = span[0] y k = span[1]: la pendiente prevista."""
    first, slope = exponent(start), exponent(ratio)
    ends = [ax.px(k, first + slope * (k - span[0])) for k in span]
    c.line(ends, color=MUTE, width=THIN, dashed=True)


__all__ = [
    "DIGITS", "NonPositiveError", "decade_ticks", "exponent", "log_points", "log_series",
    "rate_line", "series_line",
]
