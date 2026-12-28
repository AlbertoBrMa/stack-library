"""Capítulo 5: fuerza esperada del electroimán frente al entrehierro, con su margen."""

from figures.mach_magnetic import Electromagnet
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, MUTE, YEL
from figures.svg import Canvas

EM = Electromagnet()
GS = [0.5 + 2.5 * k / 100 for k in range(101)]
G = 9.81


def grams(g_mm: float) -> float:
    return EM.force(g_mm * 1e-3, fringing=True) / G * 1e3


def draw() -> str:
    c = Canvas(620, 360)
    ax = Plot(80, 30, 480, 260, (0.5, 3.0), (5, 1000), y_log=True)
    ax.frame(c, ticks([0.5, 1, 1.5, 2, 2.5, 3]),
             [(10, "10 g"), (100, "100 g"), (1000, "1000 g")],
             "entrehierro g en cada pata (mm)", "fuerza en gramos-fuerza (lo que marca la báscula)")
    band = [ax.px(g, grams(g) * 1.25) for g in GS] + [ax.px(g, grams(g) * 0.7)
                                                       for g in reversed(GS)]
    c.polygon(band, fill=BLUE_BG)
    ax.curve(c, [(g, grams(g)) for g in GS], color=BLUE)
    for g in (0.5, 0.75, 1, 1.5, 2, 3):
        c.circle(*ax.px(g, grams(g)), 4, fill=YEL)
    ax.label(c, 1.6, 150, "margen: \N{MINUS SIGN}30 % a +25 %", MUTE)
    ax.label(c, 0.6, 25, "valor esperado", BLUE)
    return c.render()
