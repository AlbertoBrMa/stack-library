"""Capítulo 9: búsqueda sobre la respuesta; el predicado k*k > 40 pasa de falso a verdadero."""

from figures.dsa import CELL_H
from figures.dsa_sort import INDICES_BELOW, POINTERS_ABOVE, Step, array_steps, span
from figures.style import WARM, YEL
from figures.svg import Canvas

N = 40
KS = range(11)
FIRST_TRUE = next(k for k in KS if k * k > N)
VALUES = ["V" if k * k > N else "F" for k in KS]
CELL_W = 40
LABEL_W = 96
TOP = 6

STEPS = [
    Step("k·k > 40", VALUES, {k: WARM for k in KS if k >= FIRST_TRUE},
         {FIRST_TRUE: "primer verdadero: k = 7"}, indices=True),
]


def draw() -> str:
    c = Canvas(560, 150)
    array_steps(c, 0, TOP, STEPS, label_w=LABEL_W, cell_w=CELL_W)
    y = TOP + POINTERS_ABOVE + CELL_H + INDICES_BELOW + 6
    left = LABEL_W
    split = LABEL_W + FIRST_TRUE * CELL_W
    span(c, left + 4, split - 4, y, "falso: k·k ≤ 40 (el último es isqrt(40) = 6)")
    span(c, split + 4, LABEL_W + len(KS) * CELL_W - 4, y, "verdadero", color=YEL)
    return c.render()
