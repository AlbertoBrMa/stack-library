"""Rótulos comunes de las gráficas de *Cálculo*.

- `pow10_label` y `power_ticks`: marcas en potencias de diez con el exponente en superíndice
  («10⁻⁸»; 10⁰ se escribe «1»), que `plot_axes.decades` escribiría como «1e-08»;
- `grouped`: números con coma decimal y punto de millares («52.812,5»);
- `legend`: leyenda de curvas, una muestra de línea y su texto por fila.
"""

from collections.abc import Iterable, Sequence
from typing import Final

from figures.plot_axes import Tick
from figures.style import SMALL_SIZE
from figures.svg import Canvas, TextStyle

SUPERSCRIPTS: Final = str.maketrans("-0123456789", "\N{SUPERSCRIPT MINUS}⁰¹²³⁴⁵⁶⁷⁸⁹")
LEGEND_ROW: Final = 26.0        # px entre filas de la leyenda
LEGEND_SAMPLE: Final = 24.0     # px de la muestra de línea
LEGEND_GAP: Final = 8.0         # px entre la muestra y el texto
BACKDROP_H: Final = 18.0
BACKDROP_PAD: Final = 4.0
CHAR_WIDTH: Final = 0.58        # ancho medio de un carácter, en tamaños de letra


def pow10_label(exponent: int) -> str:
    """Rótulo de 10 elevado a `exponent`: «10⁻⁸», «10⁴» y, para el cero, «1»."""
    return "1" if exponent == 0 else "10" + str(exponent).translate(SUPERSCRIPTS)


def power_ticks(exponents: Iterable[int]) -> list[Tick]:
    """Marcas de un eje logarítmico en 10ᵏ, rotuladas con `pow10_label`.

    El valor sale de leer «1e<k>», que se redondea igual en cualquier máquina (`10.0 ** k` pasa
    por la libm).
    """
    return [(float(f"1e{k}"), pow10_label(k)) for k in exponents]


def grouped(value: float, digits: int = 0) -> str:
    """`value` con `digits` decimales, coma decimal y punto de millares: 52812.5 → «52.812,5»."""
    text = f"{value:,.{digits}f}"
    swapped = text.replace(",", "\0").replace(".", ",").replace("\0", ".")
    return swapped.replace("-", "\N{MINUS SIGN}")


def legend(
    c: Canvas, x: float, top: float, rows: Sequence[tuple[str, str]], *,
    row: float = LEGEND_ROW, backdrop: bool = False,
) -> None:
    """Una muestra de línea y su texto por fila, con el color de cada curva.

    Con `backdrop`, cada fila lleva un fondo que tapa lo de debajo (curvas de nivel, rejilla).
    """
    for k, (text, color) in enumerate(rows):
        y = top + k * row
        if backdrop:
            width = LEGEND_SAMPLE + LEGEND_GAP + len(text) * SMALL_SIZE * CHAR_WIDTH
            c.backdrop(x - BACKDROP_PAD, y - BACKDROP_H / 2, width + 2 * BACKDROP_PAD, BACKDROP_H,
                       radius=3)
        c.line([(x, y), (x + LEGEND_SAMPLE, y)], color=color)
        style = TextStyle(anchor="start", size=SMALL_SIZE, color=color)
        c.text(x + LEGEND_SAMPLE + LEGEND_GAP, y, text, style)


__all__ = ["grouped", "legend", "pow10_label", "power_ticks"]
