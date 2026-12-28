"""Capítulo 25: perfiles de huecos de la Orden TED/749/2020 (figuras 13 y 14 de su anexo I)."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

PARK = [(-0.2, 1.0), (0.0, 1.0), (0.0, 0.05), (0.2, 0.05), (1.5, 0.85), (2.0, 0.85)]
SYNC = [(0.0, 0.05), (0.15, 0.05), (0.15, 0.7), (0.5, 0.7), (1.5, 0.85), (2.0, 0.85)]
DIP = [(-0.2, 1.0), (0.0, 1.0), (0.0, 0.5), (0.25, 0.5), (0.25, 1.0), (2.0, 1.0)]


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 290, (-0.2, 2.0), (0.0, 1.1))
    ax.frame(c, ticks([0.0, 0.2, 0.5, 1.0, 1.5, 2.0], 1, " s"),
             ticks([0.05, 0.5, 0.7, 0.85, 1.0], 2),
             "tiempo desde el inicio de la falta", "tensión en el punto de conexión (p.u.)")
    ax.curve(c, DIP, color=MUTE, dashed=True)
    ax.curve(c, SYNC, color=YEL)
    ax.curve(c, PARK, color=BLUE)
    ax.label(c, 0.28, 0.56, "hueco de ejemplo", MUTE)
    ax.label(c, 0.52, 0.64, "módulos síncronos (figura 13)", YEL)
    ax.label(c, 0.8, 0.3, "módulos de parque eléctrico (figura 14)", BLUE)
    ax.note(c, 1.2, 0.15, "por debajo: puede desconectarse", color=MUTE)
    return c.render()
