"""Capítulo 14: módulo de la media móvil de 4 y de 8 muestras a 10 kHz."""

from figures.plot_axes import Plot, db, ticks
from figures.sig_discrete import freq_response
from figures.style import BLUE, YEL
from figures.svg import Canvas

FS = 10_000
FREQS = [5 * k for k in range(1001)]


def mean_db(n: int, f: float) -> float:
    return db(freq_response([1 / n] * n, [1], f, FS))


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0, 5000), (-40, 0))
    x_ticks = ticks(range(0, 5001, 1250), unit="Hz")
    y_ticks = ticks(range(-40, 1, 10), unit="dB")
    ax.frame(c, x_ticks, y_ticks, "frecuencia", "|H|", x_grid=True)
    ax.function(c, lambda f: mean_db(4, f), FREQS, color=YEL)
    ax.function(c, lambda f: mean_db(8, f), FREQS, color=BLUE)
    ax.label(c, 2700, -5, "N = 4: cero en fs/4", YEL)
    ax.label(c, 380, -22, "N = 8: ceros en 1250, 2500, 3750 Hz", BLUE)
    return c.render()
