"""Capítulo 17: las curvas normal, muy y extremadamente inversa de la IEC 60255-151."""

from figures.grid_model_relays import iec_time
from figures.grid_protection import tc_plot
from figures.plot_axes import logspace
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(640, 400)
    ax = tc_plot(c, (70, 40, 530, 290), (1, 30), (0.1, 1000), ("múltiplo del arranque, I/Is",
                 "tiempo (s), TMS = 1"), i_ticks=[1, 2, 5, 10, 20], t_ticks=[0.1, 1, 10, 100, 1000])
    xs = logspace(1.02, 30, 300)
    for curve, color in (("NI", INK), ("VI", BLUE), ("EI", YEL)):
        ax.curve(c, [(m, iec_time(m, 1.0, curve)) for m in xs], color=color)
    ax.label(c, 11, 3.6, "normal inversa (NI)", INK)
    ax.label(c, 1.6, 30, "muy inversa (VI)", BLUE)
    ax.label(c, 1.55, 300, "extremadamente inversa (EI)", YEL)
    return c.render()
