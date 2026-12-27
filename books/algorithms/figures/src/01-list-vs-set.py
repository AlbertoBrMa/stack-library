"""Capítulo 1: buscar un id en una lista (todas las casillas) o en un conjunto (una casilla)."""

from figures.dsa import array_row
from figures.style import ACCENT, BLUE, MUTE, MUTED, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

LEFT = 150
CELL = 52
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
TITLE = TextStyle(anchor="end", weight="600")


def draw() -> str:
    c = Canvas(600, 250)
    c.text(LEFT - 14, 62, "lista", TITLE)
    ids = ["17", "60", "88", "51", "31", "70", "13"]
    array_row(c, LEFT, 45, ids, cell_w=CELL, tones=dict.fromkeys(range(7), WARM))
    y = 95
    c.arrow([(LEFT + 10, y), (LEFT + 7 * CELL - 10, y)], color=BLUE)
    c.text(LEFT, y + 22, "busca 42: compara con las 7 casillas y no está", NOTE)

    c.text(LEFT - 14, 182, "conjunto", TITLE)
    table = ["88", "17", "", "51", "60", "13", "70", "31"]  # cada id en su casilla id % 8
    tones = {i: MUTED for i, v in enumerate(table) if not v}
    tones[2] = ACCENT
    array_row(c, LEFT, 165, table, cell_w=CELL, tones=tones)
    target = LEFT + 2 * CELL + CELL / 2
    c.arrow([(target, 228), (target, 203)], color=BLUE)
    c.text(target + 12, 226, "42 % 8 = casilla 2: vacía; 0 comparaciones", NOTE)
    return c.render()
