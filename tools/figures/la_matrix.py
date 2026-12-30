"""Matrices escritas en las figuras de *Álgebra lineal*: corchetes, entradas y resaltados.

`matrix` dibuja una matriz (o un vector columna, una matriz de una columna) con sus corchetes y
devuelve su caja, para colocar al lado un «=», un «·» u otra matriz con `operator`. Las entradas
se dan ya como texto (`entry` formatea un número con coma decimal y signo menos tipográfico,
`entries` una matriz entera y `pair_text` un vector del plano),
porque una figura enseña a veces símbolos (a₁₁, x) y a veces números. `marks` resalta celdas
sueltas con un tono: un pivote, la fila que se está restando, la columna que se multiplica.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from figures.plot_axes import decimal
from figures.style import FONT_SIZE, INK, PLAIN, STROKE, Tone, text_width
from figures.svg import Canvas, TextStyle

type Cell = tuple[int, int]

CELL_H: Final = 26          # alto de una fila
CELL_PAD: Final = 10        # hueco a cada lado de la entrada más ancha de una columna
MIN_CELL_W: Final = 26
BRACKET_W: Final = 6        # lo que sobresalen los remates del corchete
BRACKET_GAP: Final = 3      # del corchete a las celdas
MARK_RADIUS: Final = 4
OPERATOR_GAP: Final = 14


class RaggedMatrixError(ValueError):
    def __init__(self) -> None:
        super().__init__("todas las filas de la matriz tienen que tener las mismas columnas")


@dataclass(frozen=True)
class Box:
    """Caja que ocupa una matriz dibujada: (x, y) es la esquina de arriba a la izquierda."""

    x: float
    y: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def middle(self) -> float:
        return self.y + self.height / 2


def entry(value: float, digits: int | None = None) -> str:
    """Número para una celda: coma decimal y signo menos; sin `digits`, en formato corto."""
    return decimal(0.0 if value == 0 else value, digits)


def entries(rows: Sequence[Sequence[float]], digits: int | None = None) -> list[list[str]]:
    return [[entry(v, digits) for v in row] for row in rows]


def pair_text(v: Sequence[float], digits: int | None = None) -> str:
    """Un vector como «(2, 1)»; si alguna coordenada lleva coma decimal, «(1,5; 0,5)»."""
    parts = [entry(x, digits) for x in v]
    separator = "; " if any("," in part for part in parts) else ", "
    return f"({separator.join(parts)})"


def column_widths(rows: Sequence[Sequence[str]], *, mono: bool = True) -> list[float]:
    if any(len(row) != len(rows[0]) for row in rows):
        raise RaggedMatrixError
    return [
        max(MIN_CELL_W, max(text_width(row[j], FONT_SIZE, mono=mono) for row in rows) + CELL_PAD)
        for j in range(len(rows[0]))
    ]


def _bracket(c: Canvas, x: float, top: float, bottom: float, side: int) -> None:
    """Corchete vertical en x; `side` es +1 para el de la izquierda y -1 para el de la derecha."""
    tip = x + side * BRACKET_W
    c.line([(tip, top), (x, top), (x, bottom), (tip, bottom)], color=INK, width=STROKE)


def matrix(
    c: Canvas, x: float, y: float, rows: Sequence[Sequence[str]], *,
    marks: Mapping[Cell, Tone] | None = None, mono: bool = True,
    widths: Sequence[float] | None = None,
) -> Box:
    """Matriz con la esquina de arriba a la izquierda (corchete incluido) en (x, y).

    `widths` fija el ancho de cada columna (para alinear dos matrices una encima de otra).
    """
    cols = list(widths) if widths is not None else column_widths(rows, mono=mono)
    inner = x + BRACKET_GAP
    height = CELL_H * len(rows)
    for i, row in enumerate(rows):
        left = inner
        for j, text in enumerate(row):
            tone = (marks or {}).get((i, j))
            if tone is not None:
                c.rect(left + 1, y + i * CELL_H + 1, cols[j] - 2, CELL_H - 2, tone=tone,
                       radius=MARK_RADIUS)
            color = (tone or PLAIN).text
            c.text(left + cols[j] / 2, y + (i + 0.5) * CELL_H, text,
                   TextStyle(color=color, mono=mono))
            left += cols[j]
    width = sum(cols) + 2 * BRACKET_GAP
    _bracket(c, x, y, y + height, +1)
    _bracket(c, x + width, y, y + height, -1)
    return Box(x, y, width, height)


def row_marks(row: int, columns: int, tone: Tone) -> dict[Cell, Tone]:
    return {(row, j): tone for j in range(columns)}


def column_marks(column: int, rows: int, tone: Tone) -> dict[Cell, Tone]:
    return {(i, column): tone for i in range(rows)}


def operator(c: Canvas, after: Box, symbol: str, *, gap: float = OPERATOR_GAP) -> float:
    """Escribe `symbol` («=», «·», «+»…) a la derecha de `after` y devuelve dónde seguir."""
    x = after.right + gap
    c.text(x, after.middle, symbol, TextStyle(color=INK))
    return x + gap


__all__ = [
    "Box", "Cell", "RaggedMatrixError", "column_marks", "column_widths", "entries", "entry",
    "matrix", "operator", "pair_text", "row_marks",
]
