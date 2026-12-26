"""Capítulo 8: cinco posiciones de polos en el plano s y la respuesta al impulso de cada una."""

import math
from collections.abc import Callable

from figures.plot_axes import Plot, ticks
from figures.sig_laplace import draw_pz, s_axes
from figures.style import BLUE, INK, MUTE, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

type Mode = tuple[str, list[complex], Callable[[float], float], tuple[float, float], str]

MODES: list[Mode] = [
    ("A", [complex(-0.5, 0)], lambda t: math.exp(-0.5 * t), (0, 1.1), INK),
    ("B", [complex(-3, 0)], lambda t: math.exp(-3 * t), (0, 1.1), INK),
    ("C", [complex(-1, 4), complex(-1, -4)], lambda t: math.exp(-t) * math.sin(4 * t), (-1, 1),
     BLUE),
    ("D", [complex(0, 5), complex(0, -5)], lambda t: math.sin(5 * t), (-1.1, 1.1), BLUE),
    ("E", [complex(0.4, 0)], lambda t: math.exp(0.4 * t), (0, 12), YEL),
]
LETTER = TextStyle(weight="700")


def plane(c: Canvas) -> None:
    ax = Plot(70, 40, 540, 250, (-5, 2), (-6, 6))
    c.rect(ax.x(0), ax.top, ax.right - ax.x(0), ax.height, tone=Tone(YEL_BG, YEL_BG), radius=0)
    x_name = "parte real \N{GREEK SMALL LETTER SIGMA}"
    y_name = "parte imaginaria j\N{GREEK SMALL LETTER OMEGA}"
    ax.frame(c, ticks(range(-5, 3)), ticks(range(-6, 7, 3)), x_name, y_name, x_grid=True)
    s_axes(c, ax)
    ax.note(c, 1.0, 5.3, "inestable", color=YEL, anchor="middle")
    for name, poles, _, _, color in MODES:
        draw_pz(c, ax, poles, color=color)
        top = max(poles, key=lambda p: p.imag)
        c.text(ax.x(top.real) + 14, ax.y(top.imag) - 12, name, TextStyle(weight="700", color=color))


def modes(c: Canvas) -> None:
    for k, (name, _, f, y_range, color) in enumerate(MODES):
        ax = Plot(40 + k * 120, 380, 96, 80, (0, 6), y_range)
        c.line([(ax.left, ax.bottom), (ax.left, ax.top)], color=MUTE, width=1)
        zero_y = ax.y(max(y_range[0], 0))
        c.line([(ax.left, zero_y), (ax.right, zero_y)], color=MUTE, width=1)
        ax.function(c, f, steps=300, color=color)
        c.text(ax.left + ax.width / 2, ax.top - 16, name, TextStyle(weight="700", color=color))
    c.text(330, 486, "respuesta al impulso de cada uno, de 0 a 6 s", TextStyle(size=12, color=MUTE))


def draw() -> str:
    c = Canvas(660, 500)
    plane(c)
    modes(c)
    return c.render()
