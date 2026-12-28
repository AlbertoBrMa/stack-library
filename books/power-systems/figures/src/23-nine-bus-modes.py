"""Capítulo 23: forma de los dos modos de oscilación de la red de 9 nudos."""

from figures.plot_axes import Plot, decimal
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

# Forma de cada modo (ángulos normalizados a la mayor amplitud), calculada en el capítulo.
MODES = [("modo de 1,38 Hz", (-0.38, 1.00, 0.57)), ("modo de 2,13 Hz", (-0.04, -0.31, 1.00))]
COLORS = (INK, BLUE, YEL)
BAR = 0.5


def draw() -> str:
    c = Canvas(640, 330)
    for k, (title, shape) in enumerate(MODES):
        ax = Plot(70 + k * 300, 50, 240, 220, (0, 3), (-0.6, 1.2))
        y_ticks = [(v, decimal(v, 1).replace("-", "\N{MINUS SIGN}")) for v in (0, 0.5, 1.0)]
        ax.frame(c, [(0.5, "G1"), (1.5, "G2"), (2.5, "G3")], y_ticks, title,
                 "amplitud relativa del ángulo" if k == 0 else "")
        c.line([ax.px(0, 0), ax.px(3, 0)], color=MUTE)
        for i, value in enumerate(shape):
            x0, x1 = ax.x(i + 0.5 - BAR / 2), ax.x(i + 0.5 + BAR / 2)
            y0, y1 = sorted((ax.y(0), ax.y(value)))
            c.polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=COLORS[i])
            label_y = value + (0.08 if value >= 0 else -0.08)
            ax.note(c, i + 0.5, label_y, decimal(value, 2).replace("-", "\N{MINUS SIGN}"),
                    color=COLORS[i], anchor="middle")
    return c.render()
