"""Capítulo 12: búsqueda binaria en una cadena de ocho bloques."""

import itertools

from figures.blocks import BlockDiagram
from figures.style import BG, BLUE, MUTED, PLAIN, WARM

NAMES = ["USB", "protección", "3,3 V", "filtro", "micro", "driver", "motor", "sensor"]
BAD = 5          # índice del bloque averiado (el driver)
W, H, GAP, X0, Y0 = 66.0, 46.0, 12.0, 10.0, 20.0
# (orden, salida del bloque que se mide, resultado, sospechosos que quedan)
STEPS = [(1, 3, "bien", "quedan 5 a 8"), (2, 5, "mal", "quedan 5 y 6"), (3, 4, "bien", "es el 6")]


def draw() -> str:
    d = BlockDiagram(X0 * 2 + 8 * W + 7 * GAP, 300)
    boxes = []
    for k, name in enumerate(NAMES):
        tone = WARM if k == BAD else PLAIN
        x = X0 + k * (W + GAP)
        boxes.append(d.box(x, Y0, W, H, str(k + 1), [name], tone=tone))
    for a, b in itertools.pairwise(boxes):
        d.arrow(a.right(), b.left())
    for row, (order, block, result, left) in enumerate(STEPS):
        x = boxes[block].x + W + GAP / 2
        y = Y0 + H + 40 + row * 62
        d.line((x, Y0 + H), (x, y - 14), color=BLUE)
        d.canvas.circle(x, y, 12, fill=BLUE)
        d.label(x, y, str(order), color=BG, size=12, weight="700")
        side, anchor = (-20, "end") if row == 0 else (20, "start")
        d.label(x + side, y - 7, f"salida del {block + 1}: {result}", anchor=anchor, color=BLUE)
        d.label(x + side, y + 9, left, anchor=anchor)
    d.box(X0, 262, 8 * W + 7 * GAP, 30, "3 medidas para 8 bloques: 2³ = 8", tone=MUTED)
    return d.svg()
