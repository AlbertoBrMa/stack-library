"""Capítulo 4: cronograma de setup, hold y retardo reloj-salida de un biestable D."""

import itertools

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

LEFT, RIGHT = 70, 600
HALF = 13  # media altura de una señal
SLOPE = 7  # medio ancho del cruce de un bus
EDGE = 330
T_SU, T_H, T_CQ = 120, 40, 110
ROW_D, ROW_CLK, ROW_Q = 70, 150, 230


def hatch(c: Canvas, x1: float, x2: float, y: float) -> None:
    """Zona en la que el valor puede ser cualquiera."""
    x = x1 + 4
    while x + 2 * HALF <= x2:
        c.line([(x, y + HALF), (x + 2 * HALF * 0.6, y - HALF)], color=MUTE, width=THIN)
        x += 9


def bus(c: Canvas, y: float, cuts: list[float]) -> None:
    """Las dos líneas de un bus con un cruce en cada punto de `cuts`."""
    xs = [LEFT, *cuts, RIGHT]
    for a, b in itertools.pairwise(xs):
        start = a + SLOPE if a != LEFT else a
        end = b - SLOPE if b != RIGHT else b
        c.line([(start, y - HALF), (end, y - HALF)])
        c.line([(start, y + HALF), (end, y + HALF)])
    for x in cuts:
        c.line([(x - SLOPE, y - HALF), (x + SLOPE, y + HALF)])
        c.line([(x - SLOPE, y + HALF), (x + SLOPE, y - HALF)])


def span(c: Canvas, x1: float, x2: float, y: float, label: str) -> None:
    c.arrow([(x1, y), (x2, y)], color=BLUE, width=THIN, start=True)
    c.text((x1 + x2) / 2, y - 12, label, TextStyle(color=BLUE, mono=True, size=SMALL_SIZE))


def draw() -> str:
    c = Canvas(RIGHT + 10, ROW_Q + HALF + 50)
    d0, d1, q1 = EDGE - T_SU, EDGE + T_H, EDGE + T_CQ
    c.rect(d0, ROW_D - HALF - 34, T_SU + T_H, ROW_D - (ROW_D - HALF - 34) + HALF + 6,
           tone=Tone(BLUE_BG, "none"), radius=4)
    name = TextStyle(anchor="start", weight="600", mono=True)
    for y, text in ((ROW_D, "D"), (ROW_CLK, "CLK"), (ROW_Q, "Q")):
        c.text(10, y, text, name)
    bus(c, ROW_D, [d0, d1])
    hatch(c, LEFT, d0 - SLOPE, ROW_D)
    hatch(c, d1 + SLOPE, RIGHT, ROW_D)
    c.text((d0 + d1) / 2, ROW_D, "quieta", TextStyle(size=SMALL_SIZE))
    c.line([(LEFT, ROW_CLK + HALF), (EDGE, ROW_CLK + HALF), (EDGE, ROW_CLK - HALF),
            (RIGHT - 60, ROW_CLK - HALF), (RIGHT - 60, ROW_CLK + HALF), (RIGHT, ROW_CLK + HALF)])
    c.arrow([(EDGE, ROW_CLK + 2), (EDGE, ROW_CLK - 4)], width=THIN)
    c.text(EDGE + 10, ROW_CLK + HALF + 14, "flanco de subida",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    bus(c, ROW_Q, [q1])
    c.text((LEFT + q1) / 2, ROW_Q, "valor anterior", TextStyle(size=SMALL_SIZE))
    c.text((q1 + RIGHT) / 2, ROW_Q, "valor nuevo", TextStyle(size=SMALL_SIZE))
    c.line([(EDGE, ROW_D - HALF - 34), (EDGE, ROW_Q + HALF + 30)], color=MUTE, width=THIN,
           dashed=True)
    span(c, d0, EDGE, ROW_D - HALF - 12, "t_su")
    span(c, EDGE, d1, ROW_D - HALF - 12, "t_h")
    span(c, EDGE, q1, ROW_Q + HALF + 16, "")
    c.text(q1 + 10, ROW_Q + HALF + 16, "t_CQ",
           TextStyle(anchor="start", color=BLUE, mono=True, size=SMALL_SIZE))
    c.text(d0 - 10, ROW_D - HALF - 24, "ventana de setup y hold",
           TextStyle(anchor="end", size=SMALL_SIZE, color=INK))
    return c.render()
