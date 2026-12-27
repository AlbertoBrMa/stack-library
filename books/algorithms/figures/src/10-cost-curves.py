"""Capítulo 10: comparaciones de selección, cota log2(n!) y mínimo n - 1, en escala logarítmica."""

import math

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

NS = logspace(2, 1e5, 200)
SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
X_TICKS = [(10.0**e, "10" if e == 1 else f"10{str(e).translate(SUPERSCRIPT)}")
           for e in range(1, 6)]
Y_TICKS = [(10.0**e, "1" if e == 0 else f"10{str(e).translate(SUPERSCRIPT)}")
           for e in range(0, 11, 2)]
LEGEND = [
    ("selección: n(n \N{MINUS SIGN} 1)/2", YEL),
    ("n log₂ n (discontinua)", MUTE),
    ("cota inferior: log₂(n!)", BLUE),
    ("mínimo: n \N{MINUS SIGN} 1 (ya ordenado)", INK),
]


def log2_factorial(n: float) -> float:
    return math.lgamma(n + 1) / math.log(2)


def draw() -> str:
    c = Canvas(620, 400)
    ax = Plot(90, 40, 480, 290, (2, 1e5), (1, 1e10), x_log=True, y_log=True)
    ax.frame(c, X_TICKS, Y_TICKS, "n (elementos)", "comparaciones", x_grid=True)
    ax.function(c, lambda n: n * (n - 1) / 2, NS, color=YEL)
    ax.function(c, lambda n: n * math.log2(n), NS, color=MUTE, dashed=True)
    ax.function(c, log2_factorial, NS, color=BLUE)
    ax.function(c, lambda n: n - 1, NS, color=INK)
    for k, (text, color) in enumerate(LEGEND):
        ax.label(c, 2.3, 4e9 / 5**k, text, color)
    return c.render()
