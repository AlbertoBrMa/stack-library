"""Capítulo 17: el tramo que guarda cada posición de un árbol de Fenwick de 16."""

from figures.dsa_trees import view_title
from figures.style import ACCENT, MUTED, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

N = 16
CELL = 32
ROW = 18
LEFT = 60
TOP = 40
PREFIX_13 = {13, 12, 8}


def draw() -> str:
    c = Canvas(LEFT + N * CELL + 30, TOP + N * ROW + 50)
    for p in range(1, N + 1):
        x = LEFT + (p - 0.5) * CELL
        c.text(x, TOP - 14, str(p), TextStyle(size=SMALL_SIZE, mono=True))
    for i in range(1, N + 1):
        low = i & -i
        start = i - low + 1
        y = TOP + (i - 1) * ROW
        tone: Tone = ACCENT if i in PREFIX_13 else MUTED
        c.rect(LEFT + (start - 1) * CELL + 2, y + 2, low * CELL - 4, ROW - 4, tone=tone, radius=3)
        c.text(LEFT - 10, y + ROW / 2, f"t[{i}]", TextStyle(size=SMALL_SIZE, mono=True,
                                                            anchor="end"))
    view_title(c, LEFT + N * CELL / 2, TOP + N * ROW + 26,
            "en azul, los tramos que suma prefijo(13): t[13] + t[12] + t[8]")
    return c.render()
