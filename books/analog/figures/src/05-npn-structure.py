"""Capítulo 5: la estructura de un NPN (emisor N++, base P fina y colector N)."""

from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

WIDTH = 560
TOP = 70
HEIGHT = 80
# Regiones: (x, ancho, tono, rótulo dentro, terminal encima)
EMITTER = (20, 170)
BASE = (190, 90)
COLLECTOR = (280, 260)
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    c = Canvas(WIDTH, 250)
    regions = (
        (EMITTER, ACCENT, ["N++"], "emisor (E)"),
        (BASE, WARM, ["P", "(fina)"], "base (B)"),
        (COLLECTOR, PLAIN, ["N"], "colector (C)"),
    )
    for (x, w), tone, inside, terminal in regions:
        c.rect(x, TOP, w, HEIGHT, tone=tone, radius=0)
        mid = x + w / 2
        first = TOP + HEIGHT / 2 - 9 * (len(inside) - 1)
        for i, text in enumerate(inside):
            c.text(mid, first + 18 * i, text, TextStyle(weight="bold" if i == 0 else "normal"))
        c.line([(mid, TOP), (mid, TOP - 26)])
        c.circle(mid, TOP - 26, 3, fill=INK)
        c.text(mid, TOP - 44, terminal)
    junctions = (
        (BASE[0], "unión B-E", "(directa)"),
        (COLLECTOR[0], "unión B-C", "(inversa)"),
    )
    for i, (x, name, bias) in enumerate(junctions):
        label_x = x - 70 if i == 0 else x + 70
        bottom = TOP + HEIGHT
        c.line([(x, bottom), (x, bottom + 18), (label_x, bottom + 36)], color=BLUE)
        c.text(label_x, TOP + HEIGHT + 52, name, TextStyle(color=BLUE))
        c.text(label_x, TOP + HEIGHT + 70, bias, SMALL)
    return c.render()
