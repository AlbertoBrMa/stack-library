"""Capítulo 4: relleno de la LU de una estrella según el orden de eliminación."""

from figures.grid_basics import CellKind, matrix_pattern, pattern_from_edges
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

N = 6
CELL = 22.0
TITLE = TextStyle(anchor="start", weight="600")
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)


def _star(center: int) -> list[tuple[int, int]]:
    return [(center, k) for k in range(N) if k != center]


def _after(center: int) -> list[list[CellKind]]:
    """Patrón tras eliminar en orden 0, 1, 2…: si el centro va primero, se llena todo."""
    fill = [(i, j) for i in range(N) for j in range(i + 1, N)
            if center == 0 and center not in (i, j)]
    return pattern_from_edges(N, _star(center), fill)


def draw() -> str:
    c = Canvas(620, 450)
    names = [str(k) for k in range(1, N + 1)]
    rows = ((0, "Centro eliminado primero", "20 casillas de relleno"),
            (N - 1, "Centro eliminado el último", "sin relleno"))
    for k, (center, title, result) in enumerate(rows):
        top = 20 + 220 * k
        c.text(20, top, title, TITLE)
        x0 = 80.0
        matrix_pattern(c, x0, top + 40, pattern_from_edges(N, _star(center)), names, cell=CELL)
        c.text(x0 + 3 * CELL, top + 40 + N * CELL + 16, "antes", NOTE)
        c.arrow([(x0 + N * CELL + 30, top + 40 + 3 * CELL), (x0 + N * CELL + 110,
                 top + 40 + 3 * CELL)], color=MUTE)
        x1 = x0 + N * CELL + 160
        matrix_pattern(c, x1, top + 40, _after(center), names, cell=CELL)
        c.text(x1 + 3 * CELL, top + 40 + N * CELL + 16, f"después: {result}", NOTE)
    return c.render()
