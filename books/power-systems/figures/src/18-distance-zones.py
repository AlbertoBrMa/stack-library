"""Capítulo 18: escalones de las zonas del relé de distancia de L12 en N1."""

from figures.grid_protection import relay
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

LINE_Y = 60.0
BAR = 18.0
STEPS = ((0, 0.0), (48, 0.0), (48, 0.4), (72, 0.4), (72, 1.0), (120, 1.0))
BUSES = ((0, "N1"), (60, "N2"), (110, "N4"))
LABEL = TextStyle(size=SMALL_SIZE, anchor="middle")


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 150, 525, 170, (0, 125), (-0.1, 1.2))
    for km, name in BUSES:
        x = ax.x(km)
        c.line([(x, LINE_Y - BAR), (x, LINE_Y + BAR)], width=5)
        c.text(x, LINE_Y - BAR - 12, name, LABEL)
        c.line([(x, LINE_Y + BAR), (x, ax.bottom)], color=MUTE, width=1, dashed=True)
    c.line([(ax.x(0), LINE_Y), (ax.x(110), LINE_Y)])
    c.text(ax.x(30), LINE_Y - 12, "L12, 60 km", LABEL)
    c.text(ax.x(85), LINE_Y - 12, "L24, 50 km", LABEL)
    relay(c, ax.x(6), LINE_Y, "21", side=0, accent=True)
    ax.frame(c, ticks([0, 48, 60, 72, 110, 120]), ticks([0, 0.4, 1.0], 1),
             "distancia desde N1 (km)", "tiempo de disparo (s)", y_label_at=(8, -14))
    ax.curve(c, list(STEPS), color=BLUE, width=3)
    ax.curve(c, [(60, 0.0), (100, 0.0)], color=INK, dashed=True, width=3)
    ax.label(c, 8, 0.12, "zona 1: 80 % de L12", BLUE)
    ax.label(c, 40, 0.52, "zona 2: 120 %", BLUE)
    ax.label(c, 74, 1.12, "zona 3: L12 + 120 % de L24", BLUE)
    ax.label(c, 74, 0.12, "zona 1 del relé de L24", INK)
    return c.render()
