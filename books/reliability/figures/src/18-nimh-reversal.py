"""Capítulo 18: cuatro NiMH en serie con una débil, hasta que esta llega a carga cero."""

from figures.plot_axes import Plot, ticks
from figures.rel_cell import Cell
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas


def discharge() -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    healthy = Cell("nimh", 1.9, 0.025, 0.020, 1500)
    weak = Cell("nimh", 1.2, 0.15, 0.020, 1500)
    good, bad, t = [], [], 0.0
    while weak.soc > 0:
        good.append((t / 60, healthy.step(1.0, 1.0)))
        bad.append((t / 60, weak.step(1.0, 1.0)))
        t += 1.0
    return good, bad


def draw() -> str:
    c = Canvas(660, 360)
    ax = Plot(80, 40, 550, 240, (0, 80), (0.6, 1.5))
    ax.frame(c, ticks([0, 20, 40, 60, 80], unit="min"), ticks([0.6, 0.9, 1.2, 1.5], 1, "V"),
             "tiempo, descargando a 1 A", "tensión de cada celda", x_grid=True)
    good, bad = discharge()
    ax.curve(c, good, color=BLUE)
    ax.curve(c, bad, color=YEL)
    ax.curve(c, [(0, 0.9), (80, 0.9)], color=MUTE, dashed=True)
    ax.label(c, 4, 1.36, "las tres sanas, 1,9 Ah", BLUE)
    ax.label(c, 4, 1.13, "la débil, 1,2 Ah y 150 mΩ", YEL)
    ax.label(c, 2, 0.85, "corte de 0,9 V por celda", MUTE)
    ax.note(c, 79, 0.72, "a los 72 min: la débil vacía; las otras suman 3,63 V", anchor="end")
    return c.render()
