"""Capítulo 27: un count-min sketch de 4 filas por 10 columnas."""

from figures.dsa import CELL_H, CELL_W, array_row
from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

ROWS = [
    [12, 3, 41, 0, 7, 19, 2, 25, 9, 14],
    [5, 22, 8, 17, 0, 11, 30, 38, 4, 13],
    [52, 6, 1, 20, 15, 9, 27, 3, 18, 10],
    [0, 16, 24, 7, 33, 37, 5, 12, 21, 8],
]
HITS = [2, 7, 0, 5]
X0, Y0, GAP = 130, 70, 12


def draw() -> str:
    c = Canvas(X0 + 10 * CELL_W + 20, Y0 + 4 * (CELL_H + GAP) + 60)
    c.text(X0 + 5 * CELL_W, 16, "contar /api/login: un contador por fila, el que dice su hash",
           TextStyle(size=SMALL_SIZE, color=BLUE))
    for r, (row, hit) in enumerate(zip(ROWS, HITS, strict=True)):
        y = Y0 + r * (CELL_H + GAP)
        array_row(c, X0, y, [str(v) for v in row], tones={hit: ACCENT}, indices=r == 0)
        c.text(X0 - 12, y + CELL_H / 2, f"h{r + 1}(x) = {hit}",
               TextStyle(size=SMALL_SIZE, color=BLUE, anchor="end", mono=True))
    bottom = Y0 + 4 * (CELL_H + GAP) + 14
    c.text(X0 + 5 * CELL_W, bottom, "estimación = mín(41, 38, 52, 37) = 37",
           TextStyle(color=BLUE, weight="600"))
    c.text(X0 + 5 * CELL_W, bottom + 22,
           "cada contador suma también lo de los elementos que colisionan",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
