"""Capítulo 7: la capacidad que le queda a un cerámico X5R de 6,3 V con tensión continua."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

# Puntos leídos de la curva «C-DC bias» de la hoja del fabricante (25 °C, 0,5 V eficaces).
CHANGE = [
    (0, 0), (0.5, -3), (1, -10), (1.5, -20), (2, -30), (2.5, -39), (3, -47), (3.5, -54),
    (4, -60), (4.5, -65), (5, -69), (5.5, -72), (6, -75), (6.3, -77),
]


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0, 7), (0, 12))
    ax.frame(c, ticks(range(8), unit="V"), ticks([0, 2, 4, 6, 8, 10, 12], unit="\N{MICRO SIGN}F"),
             "tensión continua aplicada", "capacidad efectiva", x_grid=True)
    ax.curve(c, [(0, 10), (6.3, 10)], color=MUTE, dashed=True)
    ax.curve(c, [(v, 10 * (1 + p / 100)) for v, p in CHANGE], color=BLUE, width=2.5)
    marks = ((3.3, 10.9, "3,3 V: 4,9 \N{MICRO SIGN}F"), (5.0, 7.5, "5 V: 3,1 \N{MICRO SIGN}F"))
    for v, height, label in marks:
        ax.curve(c, [(v, 0), (v, 12)], color=YEL, dashed=True)
        ax.label(c, v, height, label, YEL)
    ax.curve(c, [(3.78, 0), (3.78, 1.2)], color=MUTE)
    ax.note(c, 3.85, 0.8, "60 % de 6,3 V", color=MUTE)
    ax.label(c, 0.15, 10.6, "nominal: 10 \N{MICRO SIGN}F", MUTE)
    return c.render()
