"""Capítulo 15: 1/(1 + x²) en [0, ∞) y la misma integral con x = t/(1 - t) en [0, 1)."""

from figures.calc_common import SHADE_OPACITY, shade_under
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, MUTE, YEL, YEL_BG
from figures.svg import Canvas

X_END = 10.0


def lorentz(x: float) -> float:
    return 1 / (1 + x * x)


def mapped(t: float) -> float:
    return 1 / ((1 - t) ** 2 + t * t)


def draw() -> str:
    c = Canvas(640, 520)
    top = Plot(80, 40, 520, 160, (0, X_END), (0, 1.1))
    top.frame(c, ticks([0, 2, 4, 6, 8, 10]), ticks([0, 0.5, 1]), "x", "f(x) = 1/(1 + x²)")
    shade_under(top, c, lorentz, (0, X_END), fill=BLUE_BG, opacity=SHADE_OPACITY)
    top.function(c, lorentz, color=BLUE)
    top.label(c, 3.0, 0.55, "área de 0 a ∞: π/2; sigue más allá del borde →", MUTE)

    low = Plot(80, 310, 520, 160, (0, 1), (0, 2.2))
    low.frame(c, ticks([0, 0.25, 0.5, 0.75, 1]), ticks([0, 1, 2]), "t",
              "f(t/(1 \N{MINUS SIGN} t))/(1 \N{MINUS SIGN} t)² = 1/((1 \N{MINUS SIGN} t)² + t²)")
    shade_under(low, c, mapped, (0, 1), fill=YEL_BG, opacity=SHADE_OPACITY)
    low.function(c, mapped, color=YEL)
    low.label(c, 0.3, 0.45, "la misma área, π/2, en [0, 1]", YEL)
    return c.render()
