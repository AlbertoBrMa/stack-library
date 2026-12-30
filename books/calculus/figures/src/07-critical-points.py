"""Capítulo 7: f(x) = x³ - 3x + 1 y su derivada, con los puntos críticos y la inflexión."""

from figures.calc_common import dot, straight
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

X_SPAN = (-2.2, 2.2)
CRITICAL = (-1.0, 1.0)
INFLECTION = 0.0


def f(x: float) -> float:
    return x**3 - 3 * x + 1


def df(x: float) -> float:
    return 3 * x**2 - 3


def draw() -> str:
    c = Canvas(600, 560)
    top = Plot(80, 40, 470, 240, X_SPAN, (-3.0, 5.0))
    top.frame(c, ticks(range(-2, 3)), ticks(range(-3, 6, 2)), "", "f(x) = x³ \N{MINUS SIGN} 3x + 1",
              x_grid=True)
    top.function(c, f, color=INK)
    for x, name in zip(CRITICAL, ("máximo local", "mínimo local"), strict=True):
        straight(top, c, (x, f(x)), 0.0, (x - 0.5, x + 0.5), color=BLUE)
        dot(top, c, x, f(x), color=BLUE)
        top.label(c, x - 0.45, f(x) + (0.7 if x < 0 else -0.7), f"{name}: f\N{PRIME} = 0", BLUE)
    straight(top, c, (INFLECTION, f(INFLECTION)), df(INFLECTION), (-0.45, 0.45), color=YEL)
    dot(top, c, INFLECTION, f(INFLECTION), color=YEL)
    top.label(c, 0.15, 1.9, "inflexión: f″ = 0", YEL)
    bottom = Plot(80, 330, 470, 170, X_SPAN, (-4.0, 12.0))
    bottom_name = "f\N{PRIME}(x) = 3x² \N{MINUS SIGN} 3"
    bottom.frame(c, ticks(range(-2, 3)), ticks(range(-4, 13, 4)), "x", bottom_name, x_grid=True)
    straight(bottom, c, (0.0, 0.0), 0.0, X_SPAN, color=MUTE)
    bottom.function(c, df, color=INK)
    for x in CRITICAL:
        dot(bottom, c, x, 0.0, color=BLUE)
    bottom.label(c, -2.1, 9.0, "f\N{PRIME} > 0: sube", MUTE)
    bottom.label(c, -0.55, 2.4, "f\N{PRIME} < 0: baja", MUTE)
    bottom.label(c, 1.35, 9.0, "f\N{PRIME} > 0: sube", MUTE)
    return c.render()
