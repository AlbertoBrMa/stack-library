"""Capítulo 24: el patrón de la matriz de Laplace de una rejilla de 4 por 4 y el de su LU."""

from typing import Final

from figures.la_svd_iter_model import fill_pattern, laplace_pattern
from figures.style import BG, BLUE, FONT_SIZE, INK, MUTE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

NODES: Final = 4
CELL: Final = 14.0
TOP: Final = 50.0
LEFT: Final = 30.0
GAP: Final = 60.0
TITLE: Final = TextStyle(size=FONT_SIZE, color=INK)
FRAME: Final = Tone("none", MUTE)
DIAGONAL_TONE: Final = Tone(BLUE, BLUE)
NEIGHBOUR: Final = Tone(BG, MUTE)
FILL: Final = Tone(YEL, YEL)


def _cell(c: Canvas, x0: float, row: int, col: int, tone: Tone) -> None:
    c.rect(x0 + col * CELL + 2, TOP + row * CELL + 2, CELL - 4, CELL - 4,
           tone=tone, radius=1, width=THIN)


def _matrix(c: Canvas, x0: float, rows: list[set[int]], original: list[set[int]],
            title: str) -> None:
    size = len(rows) * CELL
    c.rect(x0, TOP, size, size, tone=FRAME, radius=0, width=THIN)
    c.text(x0 + size / 2, TOP - 18, title, TITLE)
    for i, row in enumerate(rows):
        for j in sorted(row):
            tone = DIAGONAL_TONE if i == j else NEIGHBOUR if j in original[i] else FILL
            _cell(c, x0, i, j, tone)


def draw() -> str:
    pattern = laplace_pattern(NODES)
    size = len(pattern) * CELL
    c = Canvas(2 * LEFT + 2 * size + GAP, TOP + size + 20)
    _matrix(c, LEFT, pattern, pattern, "A")
    _matrix(c, LEFT + size + GAP, fill_pattern(pattern), pattern, "L + U")
    return c.render()
