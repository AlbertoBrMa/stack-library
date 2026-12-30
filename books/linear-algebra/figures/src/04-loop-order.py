"""Capítulo 4: el bucle interior de ijk baja por una columna de B; el de ikj recorre una fila."""

import itertools
from typing import Final

from figures.style import BLUE_BG, INK, MUTE, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 300.0
N: Final = 8
LINE: Final = 4                 # elementos por línea de caché en el dibujo
CELL: Final = 26.0
TOP: Final = 40.0
LEFTS: Final = (40.0, 340.0)
COLUMN: Final = 2
ROW: Final = 2
LINE_TONES: Final = (PLAIN, Tone(BLUE_BG, INK))
TITLE: Final = TextStyle(anchor="start", color=INK)
NOTE: Final = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def centre(left: float, i: int, j: int) -> tuple[float, float]:
    return left + (j + 0.5) * CELL, TOP + (i + 0.5) * CELL


def grid(c: Canvas, left: float, visited: set[tuple[int, int]]) -> None:
    """La matriz guardada por filas: cada fila partida en líneas de caché sombreadas a turnos."""
    for i in range(N):
        for j in range(N):
            tone = WARM if (i, j) in visited else LINE_TONES[(j // LINE) % 2]
            c.rect(left + j * CELL, TOP + i * CELL, CELL, CELL, tone=tone, radius=0, width=0.5)
        for j0 in range(0, N, LINE):
            c.rect(left + j0 * CELL, TOP + i * CELL, LINE * CELL, CELL,
                   tone=Tone("none", INK), radius=2)


def path(c: Canvas, left: float, cells: list[tuple[int, int]]) -> None:
    for (i1, j1), (i2, j2) in itertools.pairwise(cells):
        c.arrow([centre(left, i1, j1), centre(left, i2, j2)], color=INK, width=1.2)


def panel(c: Canvas, left: float, title: str, cells: list[tuple[int, int]], note: str) -> None:
    c.text(left, TOP - 22, title, TITLE)
    grid(c, left, set(cells))
    path(c, left, cells)
    c.text(left, TOP + N * CELL + 20, note, NOTE)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    down = [(i, COLUMN) for i in range(N)]
    along = [(ROW, j) for j in range(N)]
    panel(c, LEFTS[0], "ijk: baja por la columna j de B", down,
          "8 elementos en 8 líneas de caché distintas")
    panel(c, LEFTS[1], "ikj: recorre la fila k de B", along,
          "8 elementos seguidos en 2 líneas de caché")
    return c.render()
