"""Capítulo 2: frecuencia máxima del ATmega328P frente a VCC, con los puntos de su figura 29-1.

La hoja (Microchip DS40002061A, sección 29.3) da 4 MHz a 1,8 V, 10 MHz a 2,7 V y 20 MHz de 4,5 a
5,5 V, y dice que la curva es recta entre 1,8 y 2,7 V y entre 2,7 y 4,5 V.
"""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

POINTS = ((1.8, 4.0), (2.7, 10.0), (4.5, 20.0), (5.5, 20.0))
LEFT, TOP, WIDTH, HEIGHT = 70.0, 30.0, 520.0, 240.0
V0, V1, F1 = 1.5, 6.0, 22.0


def px(v: float, f: float) -> tuple[float, float]:
    return (LEFT + (v - V0) / (V1 - V0) * WIDTH, TOP + HEIGHT - f / F1 * HEIGHT)


def axes(c: Canvas) -> None:
    small = TextStyle(size=SMALL_SIZE)
    c.line([(LEFT, TOP), (LEFT, TOP + HEIGHT), (LEFT + WIDTH, TOP + HEIGHT)], color=INK)
    for f in (4, 10, 16, 20):
        x, y = px(V0, f)
        c.line([(x - 5, y), (x, y)], color=INK, width=THIN)
        c.text(x - 9, y, f"{f}", TextStyle(size=SMALL_SIZE, anchor="end"))
    for v in (1.8, 2.7, 3.3, 4.5, 5.5):
        x, y = px(v, 0)
        c.line([(x, y), (x, y + 5)], color=INK, width=THIN)
        c.text(x, y + 16, f"{v}".replace(".", ","), small)
    c.text(LEFT + WIDTH / 2, TOP + HEIGHT + 38, "VCC (V)", small)
    c.text(LEFT - 40, TOP - 12, "f máx. (MHz)", TextStyle(size=SMALL_SIZE, anchor="start"))


def draw() -> str:
    c = Canvas(640, 330)
    area = [px(POINTS[0][0], 0), *(px(v, f) for v, f in POINTS), px(POINTS[-1][0], 0)]
    c.polygon(area, fill=BLUE_BG)
    c.line([px(v, f) for v, f in POINTS], color=BLUE, width=2.5)
    for v, f in POINTS:
        x, y = px(v, f)
        c.circle(x, y, 4, fill=BLUE)
    axes(c)
    c.text(px(4.75, 6)[0], px(4.75, 6)[1], "zona de funcionamiento seguro", TextStyle(color=BLUE))
    v16 = 2.7 + (16 - 10) / (20 - 10) * (4.5 - 2.7)
    c.line([px(V0, 16), px(5.9, 16)], color=YEL, dashed=True)
    c.line([px(v16, 16), px(v16, 0)], color=YEL, width=THIN, dashed=True)
    c.text(px(v16, 16)[0] - 6, px(v16, 16)[1] - 12, "16 MHz: 3,78 V como mínimo",
           TextStyle(size=SMALL_SIZE, anchor="end", color=INK))
    f33 = 10 + (3.3 - 2.7) / 1.8 * 10
    x, y = px(3.3, f33)
    c.line([px(3.3, 0), (x, y)], color=MUTE, width=THIN, dashed=True)
    c.text(x - 6, px(3.3, 2)[1], "3,3 V: 13,3 MHz", TextStyle(size=SMALL_SIZE, anchor="end",
                                                             color=MUTE))
    return c.render()
