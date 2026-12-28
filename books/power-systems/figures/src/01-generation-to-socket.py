"""Capítulo 1: del alternador al enchufe, con los niveles de tensión de la red española."""

from figures import grid_oneline as one
from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

Y = 80.0                 # altura de la línea principal
BAR_HALF = 32.0          # medio alto de una barra vertical
R = 12.0                 # radio de cada círculo de un transformador (más pequeño que el común)
TRAFO_HALF = one.transformer_length(R) / 2
STAGE = TextStyle(size=SMALL_SIZE, color=MUTE)
LEVEL = TextStyle(size=SMALL_SIZE, color=BLUE, weight="600")


def _bar(c: Canvas, x: float, level: str) -> None:
    c.line([(x, Y - BAR_HALF), (x, Y + BAR_HALF)], width=one.BUS_WIDTH)
    c.text(x, Y - BAR_HALF - 12, level, LEVEL)


def draw() -> str:
    c = Canvas(680, 200)
    one.generator(c, 34, Y - one.GEN_RADIUS)
    c.text(34, Y - one.GEN_RADIUS - 12, "20 kV", LEVEL)
    trafos = ((100, "20/400"), (250, "400/132"), (390, "132/20"), (530, "20/0,4"))
    bars = ((150, "400 kV"), (300, "132 kV"), (440, "20 kV"), (580, "400 V"))
    ends = [34 + one.GEN_RADIUS]
    for x, ratio in trafos:
        one.transformer(c, x - TRAFO_HALF, Y, ratio, horizontal=True, radius=R)
        ends += [x - TRAFO_HALF, x + TRAFO_HALF]
    ends.append(580)
    for x1, x2 in zip(ends[::2], ends[1::2], strict=True):
        c.line([(x1, Y), (x2, Y)])
    for x, level in bars:
        _bar(c, x, level)
    c.line([(470, Y), (470, Y + 6)])
    one.load(c, 470, Y + 6, "industria")
    for x in (600, 640):
        c.line([(580, Y + 20), (x, Y + 20), (x, Y + 26)])
    one.load(c, 600, Y + 26)
    one.load(c, 640, Y + 26, "")
    c.text(622, Y + 72, "viviendas", TextStyle(size=SMALL_SIZE))
    stages = ((60, "generación"), (200, "transporte"), (345, "distribución AT"),
              (485, "media tensión"), (630, "baja tensión"))
    for x, name in stages:
        c.text(x, 180, name, STAGE)
    return c.render()
