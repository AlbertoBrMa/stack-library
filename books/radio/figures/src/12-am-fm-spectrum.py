"""Capítulo 12: espectro de una portadora modulada en AM por un tono."""

from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

M = 0.6


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(70, 30, 540, 280, (-1.6, 1.6), (0.0, 1.1))
    xt = [(-1.0, "fc \N{MINUS SIGN} fm"), (0.0, "fc"), (1.0, "fc + fm")]
    yt = [(0.0, "0"), (0.5, "0,5"), (1.0, "1")]
    ax.frame(c, xt, yt, "frecuencia", "amplitud relativa")
    ax.stems(c, [(-1.0, M / 2), (0.0, 1.0), (1.0, M / 2)], color=BLUE)
    ax.note(c, 0.05, 1.05, "portadora", color=INK)
    ax.note(c, 1.1, 0.45, "bandas laterales, m/2 = 0,3", color=MUTE)
    return c.render()
