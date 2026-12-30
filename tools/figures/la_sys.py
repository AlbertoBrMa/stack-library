"""Piezas de las figuras de la parte II de *Álgebra lineal*: matrices ampliadas y números exactos.

`augmented` dibuja una matriz ampliada [A | b] con la raya que separa el lado derecho. `short`
escribe un número (también una `Fraction`) redondeado y sin los ceros de sobra, como lo imprime el
capítulo con `round`, y `short_rows`, una matriz entera. `pattern` dibuja dónde están los no nulos
de una matriz, con un tono por casilla, para los pasos de la eliminación y el relleno.
"""

from collections.abc import Mapping, Sequence
from fractions import Fraction
from typing import Final

from figures.la_matrix import BRACKET_GAP, CELL_H, Box, Cell, column_widths, matrix
from figures.style import MUTE, MUTED, PLAIN, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

SEPARATOR_INSET: Final = 3      # la raya del lado derecho no toca los remates del corchete
PATTERN_RADIUS: Final = 2
MINUS: Final = "\N{MINUS SIGN}"
NOTE: Final = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
HEADER: Final = TextStyle(size=SMALL_SIZE, color=MUTE)
ROW_HEADER: Final = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
HEADER_GAP: Final = 12


def short(value: float | Fraction, digits: int = 4) -> str:
    """Redondeado a `digits` decimales, sin ceros finales: 1,58, 0,2524, 90."""
    text = f"{float(value):.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text == "-0" else text.replace(".", ",").replace("-", MINUS)


def short_rows(rows: Sequence[Sequence[float | Fraction]], digits: int = 4) -> list[list[str]]:
    return [[short(v, digits) for v in row] for row in rows]


def augmented(
    c: Canvas, x: float, y: float, rows: Sequence[Sequence[str]], *,
    marks: Mapping[Cell, Tone] | None = None, widths: Sequence[float] | None = None,
) -> Box:
    """Matriz ampliada: como `matrix`, con una raya discontinua antes de la última columna."""
    cols = list(widths) if widths is not None else column_widths(rows)
    box = matrix(c, x, y, rows, marks=marks, widths=cols)
    rule = x + BRACKET_GAP + sum(cols[:-1])
    c.line([(rule, y + SEPARATOR_INSET), (rule, y + box.height - SEPARATOR_INSET)],
           color=MUTE, width=THIN, dashed=True)
    return box


def pattern(
    c: Canvas, x: float, y: float, tones: Sequence[Sequence[Tone | None]], *, cell: float,
    zeros: bool = True,
) -> Box:
    """Casillas de una matriz: un cuadrado con su tono por casilla; None es un cero, que se
    dibuja como un hueco discontinuo o, con `zeros=False`, no se dibuja."""
    for i, row in enumerate(tones):
        for j, tone in enumerate(row):
            if tone is None and not zeros:
                continue
            c.rect(x + j * cell + 1, y + i * cell + 1, cell - 2, cell - 2,
                   tone=tone or MUTED, radius=PATTERN_RADIUS, width=THIN,
                   dashed=tone is None)
    n = len(tones)
    return Box(x, y, cell * len(tones[0]) if n else 0.0, cell * n)


def labelled_matrix(
    c: Canvas, x: float, y: float, rows: Sequence[Sequence[str]], names: Sequence[str], *,
    marks: Mapping[Cell, Tone] | None = None,
) -> Box:
    """Matriz con el nombre de cada columna encima y el de cada fila a la izquierda (los mismos)."""
    cols = column_widths(rows)
    box = matrix(c, x, y, rows, marks=marks, widths=cols)
    left = x + BRACKET_GAP
    for j, name in enumerate(names):
        c.text(left + sum(cols[:j]) + cols[j] / 2, y - HEADER_GAP, name, HEADER)
        c.text(x - HEADER_GAP, y + (j + 0.5) * CELL_H, name, ROW_HEADER)
    return box


def note(c: Canvas, x: float, y: float, text: str) -> None:
    c.text(x, y, text, NOTE)


__all__ = [
    "CELL_H", "PLAIN", "augmented", "labelled_matrix", "note", "pattern", "short", "short_rows",
]
