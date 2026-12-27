"""Piezas de la parte de grafos de *Estructuras de datos y algoritmos*.

- `cell_grid` dibuja una cuadrícula de casillas con texto (un laberinto, una matriz de
  adyacencia) con rótulos opcionales de filas y columnas, y devuelve su ancho y alto.
- `cell_center` da el centro de una casilla, para colocar marcas encima.
"""

from collections.abc import Mapping, Sequence

from figures.dsa import HEADER_END_STYLE, HEADER_STYLE, Cell
from figures.style import MUTE, PLAIN, Tone
from figures.svg import Canvas, Point, TextStyle

CELL = 30
LABEL_GAP = 12
WALL: Tone = Tone(MUTE, MUTE)


def cell_center(x: float, y: float, row: int, col: int, *, cell: float = CELL) -> Point:
    """Centro de la casilla (fila, columna) de una cuadrícula con su esquina en (x, y)."""
    return (x + col * cell + cell / 2, y + row * cell + cell / 2)


def cell_grid(
    canvas: Canvas, x: float, y: float, cells: Sequence[Sequence[str]], *,
    cell: float = CELL, tones: Mapping[Cell, Tone] | None = None,
    row_labels: Sequence[str] | None = None, col_labels: Sequence[str] | None = None,
    mono: bool = True,
) -> tuple[float, float]:
    """Cuadrícula con su esquina superior izquierda en (x, y); devuelve (ancho, alto).

    `cells[f][c]` es el texto de cada casilla (puede ser vacío) y `tones` destaca casillas por
    (fila, columna). Los rótulos de filas van a la izquierda y los de columnas encima, fuera
    del ancho y el alto devueltos.
    """
    tones = tones or {}
    if not cells:
        return 0.0, 0.0
    ncols = max(len(row) for row in cells)
    for r, row in enumerate(cells):
        for c in range(ncols):
            tone = tones.get((r, c), PLAIN)
            canvas.rect(x + c * cell, y + r * cell, cell, cell, tone=tone, radius=0)
            text = row[c] if c < len(row) else ""
            if text:
                cx, cy = cell_center(x, y, r, c, cell=cell)
                canvas.text(cx, cy, text, TextStyle(mono=mono, color=tone.text))
    for r, label in enumerate(row_labels or []):
        canvas.text(x - LABEL_GAP, y + r * cell + cell / 2, label, HEADER_END_STYLE)
    for c, label in enumerate(col_labels or []):
        canvas.text(x + c * cell + cell / 2, y - LABEL_GAP, label, HEADER_STYLE)
    return ncols * cell, len(cells) * cell


__all__ = ["CELL", "WALL", "cell_center", "cell_grid"]
