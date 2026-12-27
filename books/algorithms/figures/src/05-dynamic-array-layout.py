"""Capítulo 5: un array dinámico, con su cabecera (datos, len, cap) y el bloque reservado."""

from figures.dsa import CELL_H, CELL_W, array_row
from figures.style import ACCENT, BLUE, INK, MUTE, MUTED, SMALL_SIZE
from figures.svg import Canvas, TextStyle

VALUES = ["7", "3", "9", "4", "1", "", "", ""]
LENGTH = 5
HEADER_X, HEADER_Y, HEADER_W, ROW_H = 20, 34, 120, 30
ARRAY_X, ARRAY_Y = 200, 40


def bracket(c: Canvas, x0: float, x1: float, y: float, label: str) -> None:
    """Corchete horizontal bajo las casillas de x0 a x1, con su rótulo debajo."""
    c.line([(x0, y - 6), (x0, y), (x1, y), (x1, y - 6)], color=MUTE)
    c.text((x0 + x1) / 2, y + 12, label, TextStyle(size=SMALL_SIZE, color=MUTE, mono=True))


def draw() -> str:
    c = Canvas(540, 160)
    rows = ["datos", "len = 5", "cap = 8"]
    for i, text in enumerate(rows):
        y = HEADER_Y + i * ROW_H
        c.rect(HEADER_X, y, HEADER_W, ROW_H, radius=0)
        c.text(HEADER_X + 10, y + ROW_H / 2, text, TextStyle(mono=True, anchor="start"))
    dot = (HEADER_X + HEADER_W - 16, HEADER_Y + ROW_H / 2)
    c.circle(dot[0], dot[1], 3, fill=INK)
    c.arrow([dot, (HEADER_X + HEADER_W + 20, dot[1]), (HEADER_X + HEADER_W + 20, ARRAY_Y + 17),
             (ARRAY_X, ARRAY_Y + CELL_H / 2)], color=INK)
    tones = {i: ACCENT if i < LENGTH else MUTED for i in range(len(VALUES))}
    array_row(c, ARRAY_X, ARRAY_Y, VALUES, tones=tones)
    bottom = ARRAY_Y + CELL_H + 18
    bracket(c, ARRAY_X + 2, ARRAY_X + LENGTH * CELL_W - 2, bottom, "len: ocupados")
    bracket(c, ARRAY_X + 2, ARRAY_X + len(VALUES) * CELL_W - 2, bottom + 40, "cap: reservados")
    free_x = ARRAY_X + (LENGTH + len(VALUES)) / 2 * CELL_W
    c.text(free_x, bottom + 8, "huecos libres",
           TextStyle(size=SMALL_SIZE, color=BLUE))
    return c.render()
