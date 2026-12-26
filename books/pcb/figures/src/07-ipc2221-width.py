"""Capítulo 7: ancho de pista según la fórmula de IPC-2221."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

MIL = 25.4e-6
EXTERIOR = 35e-6
INTERIOR = 17.5e-6
Y_CLIP = 8.2
CURRENTS = [k / 50 for k in range(1, 251)]


def width_mm(current: float, rise: float, thickness: float, k: float) -> float:
    area_mil2 = float((current / (k * rise**0.44)) ** (1 / 0.725))
    return area_mil2 / (thickness / MIL) * MIL * 1000


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 440, 290, (0, 5), (0, 8))
    ax.frame(
        c,
        ticks(range(6)),
        ticks(range(0, 9, 2)),
        "corriente continua (A)",
        "ancho de la pista (mm)",
        x_grid=True,
    )
    for current, name in ((1.0, "1 A"), (2.77, "2,77 A"), (4.86, "4,86 A")):
        x = ax.px(current, 0)[0]
        c.line([(x, ax.top), (x, ax.bottom)], color=MUTE, width=THIN)
        c.backdrop(x + 2, ax.px(0, 5)[1] - 8, len(name) * 7.5 + 4, 16, radius=3)
        c.text(x + 5, ax.px(0, 5)[1], name, TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    ax.function(c, lambda i: width_mm(i, 10, EXTERIOR, 0.048), CURRENTS, color=BLUE)
    ax.function(c, lambda i: width_mm(i, 20, EXTERIOR, 0.048), CURRENTS, color=BLUE, dashed=True)
    inner = [i for i in CURRENTS if width_mm(i, 10, INTERIOR, 0.024) <= Y_CLIP]
    ax.function(c, lambda i: width_mm(i, 10, INTERIOR, 0.024), inner, color=YEL)
    ax.label(c, 5, width_mm(5, 10, EXTERIOR, 0.048), "exterior, 10 °C", BLUE)
    ax.label(c, 5, width_mm(5, 20, EXTERIOR, 0.048) - 0.3, "exterior, 20 °C", BLUE)
    ax.label(c, 2.9, 7.2, "interior 17,5 \N{MICRO SIGN}m, 10 °C", YEL)
    c.text(530, 310, "cobre exterior:", TextStyle(anchor="start", size=SMALL_SIZE, color=INK))
    c.text(530, 326, "35 \N{MICRO SIGN}m", TextStyle(anchor="start", size=SMALL_SIZE, color=INK))
    return c.render()
