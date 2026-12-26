"""Capítulo 1: diagrama de bloques de fiabilidad en serie y con la fuente duplicada."""

from figures.style import ACCENT, INK, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

BOX_W, BOX_H, GAP = 86, 40, 16
CHAIN = [("regulador", "0,99"), ("micro", "0,995"), ("conector", "0,98"), ("relé", "0,97")]
NAME = TextStyle(size=SMALL_SIZE)
VALUE = TextStyle(size=SMALL_SIZE, mono=True)


def box(c: Canvas, x: float, y: float, name: str, value: str, *, warm: bool = False) -> None:
    c.rect(x, y, BOX_W, BOX_H, tone=WARM if warm else PLAIN)
    c.text(x + BOX_W / 2, y + 13, name, NAME)
    c.text(x + BOX_W / 2, y + 28, value, VALUE)


def chain(c: Canvas, x: float, y: float) -> float:
    """Los cuatro bloques comunes en fila desde x; devuelve el x final."""
    for name, value in CHAIN:
        c.line([(x, y + BOX_H / 2), (x + GAP, y + BOX_H / 2)])
        x += GAP
        box(c, x, y, name, value)
        x += BOX_W
    return x


def result(c: Canvas, x: float, y: float, text: str) -> None:
    c.line([(x, y), (x + GAP, y)])
    c.rect(x + GAP, y - 16, 80, 32, tone=ACCENT)
    c.text(x + GAP + 40, y, text, TextStyle(mono=True, color=INK))


def draw() -> str:
    c = Canvas(660, 300)
    c.text(10, 18, "en serie", TextStyle(anchor="start"))
    y1 = 40
    box(c, 10, y1, "fuente", "0,95", warm=True)
    end = chain(c, 10 + BOX_W, y1)
    result(c, end, y1 + BOX_H / 2, "R = 0,89")

    c.text(10, 140, "con la fuente duplicada", TextStyle(anchor="start"))
    top, bottom = 160, 230
    mid = (top + bottom + BOX_H) / 2
    box(c, 20, top, "fuente", "0,95", warm=True)
    box(c, 20, bottom, "fuente", "0,95", warm=True)
    left, right = 10, 20 + BOX_W + 10
    c.line([(left, top + BOX_H / 2), (left, bottom + BOX_H / 2)])
    c.line([(right, top + BOX_H / 2), (right, bottom + BOX_H / 2)])
    for y in (top, bottom):
        c.line([(left, y + BOX_H / 2), (20, y + BOX_H / 2)])
        c.line([(20 + BOX_W, y + BOX_H / 2), (right, y + BOX_H / 2)])
    c.text(20 + BOX_W / 2, bottom + BOX_H + 14, "las dos: 0,9975", VALUE)
    end = chain(c, right, mid - BOX_H / 2)
    result(c, end, mid, "R = 0,93")
    return c.render()
