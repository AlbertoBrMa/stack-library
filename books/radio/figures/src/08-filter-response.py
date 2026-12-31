"""Capítulo 8: respuesta de un filtro paso banda de segundo orden, con dos calidades Q."""

import math

from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas, TextStyle

F0 = 433.0


def response_db(f: float, q: float) -> float:
    x = q * (f / F0 - F0 / f)
    return -10 * math.log10(1 + x * x)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 30, 540, 290, (400.0, 466.0), (-40.0, 0.0))
    xt = [(400.0, "400"), (420.0, "420"), (433.0, "433"), (450.0, "450"), (466.0, "466")]
    yt = [
        (0.0, "0"),
        (-3.0, "\N{MINUS SIGN}3"),
        (-10.0, "\N{MINUS SIGN}10"),
        (-20.0, "\N{MINUS SIGN}20"),
        (-40.0, "\N{MINUS SIGN}40"),
    ]
    ax.frame(c, xt, yt, "frecuencia (MHz)", "atenuación (dB)")
    ax.function(c, lambda f: response_db(f, 10.0), color=MUTE, steps=500)
    ax.function(c, lambda f: response_db(f, 60.0), color=BLUE, steps=500)
    ax.label(c, 402, -22, "Q = 10 (LC)", MUTE)
    ax.label(c, 436, -3, "Q = 60 (SAW)", BLUE)
    caption = "Filtro de 433 MHz, idealizado: solo cambia la anchura de la banda"
    c.text(320, 360, caption, TextStyle(size=12, color=INK))
    return c.render()
