"""Capítulo 2: curvas de magnetización de la ferrita N27 a 25 y 100 °C (lectura de la hoja)."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

# Lectura aproximada de las curvas de la hoja de N27 (EPCOS, 2006): H en A/m, B en T.
N27_25 = [(0, 0), (30, 0.075), (60, 0.25), (93, 0.35), (152, 0.40), (239, 0.45), (449, 0.48),
          (1200, 0.49)]
N27_100 = [(0, 0), (30, 0.07), (55, 0.25), (90, 0.33), (150, 0.37), (300, 0.395), (600, 0.405),
           (1200, 0.41)]
MU0 = 4e-7 * 3.141592653589793


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 30, 520, 260, (0, 1200), (0, 0.55))
    ax.frame(c, ticks([0, 200, 400, 600, 800, 1000, 1200]), ticks([0, 0.1, 0.2, 0.3, 0.4, 0.5]),
             "H (A/m)", "B (T)")
    ax.curve(c, N27_25, color=BLUE)
    ax.curve(c, N27_100, color=YEL)
    ax.curve(c, [(0, 0), (1200, MU0 * 1200)], color=MUTE, dashed=True)
    ax.label(c, 700, 0.505, "N27 a 25 °C", BLUE)
    ax.label(c, 700, 0.36, "N27 a 100 °C", YEL)
    ax.label(c, 700, 0.05, "aire: B = \N{MICRO SIGN}0·H (1,5 mT a 1200 A/m)", MUTE)
    ax.label(c, 120, 0.2, "pendiente: \N{MICRO SIGN}", MUTE)
    return c.render()
