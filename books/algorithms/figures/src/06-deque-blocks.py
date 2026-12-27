"""Capítulo 6: una deque de CPython, bloques de casillas contiguas en una lista doble."""

from dataclasses import replace
from itertools import pairwise

from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

CELL = 18
LINK = 18
SLOTS = 8                       # se dibujan 8 casillas por cada 64
H = 34
GAP = 30
LEFT = 30
TOP = 96
BLOCK_W = LINK + SLOTS * CELL + LINK
# Casillas ocupadas: el primer bloque, a medias por la izquierda; el último, por la derecha.
FILLED = [range(5, 8), range(0, 8), range(0, 3)]


def block(c: Canvas, x: float, filled: range, *, first: bool, last: bool) -> None:
    c.rect(x, TOP, BLOCK_W, H, radius=0)
    for i in range(SLOTS):
        tone: Tone = ACCENT if i in filled else PLAIN
        c.rect(x + LINK + i * CELL, TOP, CELL, H, tone=tone, radius=0)
    for cx, null in ((x + LINK / 2, first), (x + BLOCK_W - LINK / 2, last)):
        if null:
            c.line([(cx - 5, TOP + H - 8), (cx + 5, TOP + 8)], color=MUTE)
        else:
            c.circle(cx, TOP + H / 3 if cx > x + BLOCK_W / 2 else TOP + 2 * H / 3, 3, fill=INK)


def pointer_below(c: Canvas, x: float, label: str) -> None:
    c.arrow([(x, TOP + H + 30), (x, TOP + H + 3)], color=BLUE)
    c.text(x, TOP + H + 42, label, TextStyle(size=SMALL_SIZE, color=BLUE, weight="600", mono=True))


def draw() -> str:
    c = Canvas(640, 200)
    xs = [LEFT + k * (BLOCK_W + GAP) for k in range(len(FILLED))]
    for k, x in enumerate(xs):
        block(c, x, FILLED[k], first=k == 0, last=k == len(FILLED) - 1)
        c.text(x + BLOCK_W / 2, TOP - 12, "bloque: 64 casillas",
               TextStyle(size=SMALL_SIZE, color=MUTE))
    for a, b in pairwise(xs):
        c.arrow([(a + BLOCK_W - LINK / 2, TOP + H / 3), (b, TOP + H / 3)], color=INK)
        c.arrow([(b + LINK / 2, TOP + 2 * H / 3), (a + BLOCK_W, TOP + 2 * H / 3)], color=INK)
    centre = xs[1] + BLOCK_W / 2
    c.rect(centre - 60, 8, 120, 30, radius=6)
    c.text(centre, 23, "deque", TextStyle(mono=True))
    style = TextStyle(size=SMALL_SIZE, color=BLUE, weight="600", mono=True)
    c.arrow([(centre - 60, 23), (xs[0] + BLOCK_W / 2, 23), (xs[0] + BLOCK_W / 2, TOP - 26)],
            color=BLUE)
    c.text(xs[0] + BLOCK_W / 2 + 6, 46, "leftblock", replace(style, anchor="start"))
    c.arrow([(centre + 60, 23), (xs[2] + BLOCK_W / 2, 23), (xs[2] + BLOCK_W / 2, TOP - 26)],
            color=BLUE)
    c.text(xs[2] + BLOCK_W / 2 - 6, 46, "rightblock", replace(style, anchor="end"))
    pointer_below(c, xs[0] + LINK + 5 * CELL + CELL / 2, "leftindex")
    pointer_below(c, xs[2] + LINK + 2 * CELL + CELL / 2, "rightindex")
    return c.render()
