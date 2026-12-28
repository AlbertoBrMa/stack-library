"""Capítulo 7: potencia frente a tensión de las cargas de impedancia, corriente y potencia fijas."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

V_N2 = 0.97


def draw() -> str:
    c = Canvas(610, 360)
    ax = Plot(70, 40, 360, 240, (0.8, 1.1), (0.6, 1.25))
    ax.frame(c, ticks([0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1], 2),
             ticks([0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2], 1),
             "tensión (por unidad)", "potencia consumida (por unidad de la nominal)", x_grid=True)
    ax.function(c, lambda v: 1.0, color=INK)
    ax.function(c, lambda v: v, color=YEL)
    ax.function(c, lambda v: v * v, color=BLUE)
    ax.curve(c, [(V_N2, 0.6), (V_N2, 1.25)], color=MUTE)
    for value, color in ((1.0, INK), (V_N2, YEL), (V_N2**2, BLUE)):
        x, y = ax.px(V_N2, value)
        c.circle(x, y, 4, fill=color)
    ax.note(c, 1.103, 1.0, "potencia constante", color=INK)
    ax.note(c, 1.103, 1.1, "corriente constante", color=YEL)
    ax.note(c, 1.103, 1.21, "impedancia constante", color=BLUE)
    ax.note(c, 0.974, 0.64, "N2: 0,97", color=MUTE)
    return c.render()
