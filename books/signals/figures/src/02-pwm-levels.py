"""Capítulo 2: un PWM de 5 V con D = 0,25, su media (1,25 V) y su valor eficaz (2,5 V)."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

D = 0.25


def draw() -> str:
    c = Canvas(640, 330)
    ax = Plot(80, 40, 500, 210, (0, 3), (0, 6))
    ax.frame(c, ticks([0, 1, 2, 3], unit="ms"), ticks([0, 1.25, 2.5, 5], unit="V"),
             "tiempo (PWM de 1 kHz)", "tensión del pin")
    points: list[tuple[float, float]] = [(0, 0)]
    for k in range(3):
        points += [(k, 5), (k + D, 5), (k + D, 0), (k + 1, 0)]
    ax.curve(c, points, color=INK)
    ax.curve(c, [(0, 1.25), (3, 1.25)], color=BLUE, dashed=True)
    ax.curve(c, [(0, 2.5), (3, 2.5)], color=YEL, dashed=True)
    ax.label(c, 1.35, 1.55, "media: 5·D = 1,25 V", BLUE)
    ax.label(c, 1.35, 2.8, "eficaz: 5·√D = 2,5 V", YEL)
    ax.label(c, 0.3, 5.45, "5 V durante D·T", INK)
    return c.render()
