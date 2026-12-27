"""Capítulo 8: el orden de una caché LRU de capacidad 3 tras cada operación."""

from dataclasses import replace

from figures.dsa import CELL_H, array_row
from figures.style import ACCENT, MUTE, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

CELL = 44
LABEL_W = 230
ROW_GAP = 52
# (operación, orden de la más reciente a la menos, posición destacada, expulsada)
STEPS: list[tuple[str, list[str], int | None, str]] = [
    ("put a, put b, put c", ["c", "b", "a"], 0, ""),
    ("get a: a pasa al frente", ["a", "c", "b"], 0, ""),
    ("put d: lleno, sale b", ["d", "a", "c"], 0, "b"),
    ("put c (actualizar es usar)", ["c", "d", "a"], 0, ""),
    ("put e: lleno, sale a", ["e", "c", "d"], 0, "a"),
]


def draw() -> str:
    top = 34
    c = Canvas(560, top + len(STEPS) * ROW_GAP)
    head = TextStyle(size=SMALL_SIZE, color=MUTE)
    c.text(LABEL_W, 14, "más reciente → menos reciente", replace(head, anchor="start"))
    for r, (op, order, accent, evicted) in enumerate(STEPS):
        y = top + r * ROW_GAP
        c.text(16, y + CELL_H / 2, op, TextStyle(size=SMALL_SIZE, anchor="start", mono=True))
        tones: dict[int, Tone] = {} if accent is None else {accent: ACCENT}
        array_row(c, LABEL_W, y, order, cell_w=CELL, tones=tones, indices=False)
        if evicted:
            x = LABEL_W + 3 * CELL + 28
            array_row(c, x, y, [evicted], cell_w=CELL, tones={0: WARM}, indices=False)
            c.text(x + CELL + 10, y + CELL_H / 2, "expulsada",
                   TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    return c.render()
