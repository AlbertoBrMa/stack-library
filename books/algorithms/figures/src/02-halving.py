"""Capítulo 2: partir 16 casillas por la mitad hasta quedarse con una (log₂ 16 = 4)."""

from figures.dsa import FAINT, HIGHLIGHT, array_row
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

CELL = 30
ROW_GAP = 48
LEFT = 20
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def draw() -> str:
    c = Canvas(640, 300)
    size = 16
    for step in range(5):
        y = 20 + step * ROW_GAP
        kept = size // 2 if size > 1 else 1
        tones = {i: HIGHLIGHT if i < kept else FAINT for i in range(size)}
        array_row(c, LEFT, y, [""] * size, cell_w=CELL, tones=tones, indices=False)
        casillas = "casilla" if size == 1 else "casillas"
        partidas = "partida" if step == 1 else "partidas"
        c.text(LEFT + 16 * CELL + 16, y + 17, f"{size} {casillas}: {step} {partidas}", NOTE)
        size //= 2
    c.text(LEFT, 272, "16 → 8 → 4 → 2 → 1: cuatro mitades, log₂ 16 = 4", NOTE)
    return c.render()
