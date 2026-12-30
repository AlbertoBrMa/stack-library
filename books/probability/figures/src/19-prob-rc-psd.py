"""Capítulo 19: densidad de Welch de la salida del RC discreto (τ = 20 muestras) y 2·|H|²."""

import math
from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_plot import steady
from figures.plot_axes import Plot, logspace
from figures.prob_plot import rng
from figures.prob_proc_model import white
from figures.prob_proc_plot import log_log, thinned
from figures.prob_proc_spectrum import rc_gain2, welch
from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas

LOG_STEP: Final = 0.004      # décadas entre puntos dibujados

SAMPLES: Final = 100_000
SEGMENT: Final = 1024
TAU: Final = 20
INPUT_DENSITY: Final = 2.0          # unilateral, sigma = 1 y fs = 1
COEF: Final = steady(math.exp(-1 / TAU))    # y[n] = a·y[n-1] + (1 - a)·x[n]
PLOT: Final = Plot(70.0, 30.0, 520.0, 300.0, (-3.0, -0.3), (-3.3, 0.8))


def output() -> list[float]:
    y, out = 0.0, [0.0]
    for x in white(SAMPLES, rng()):
        y = COEF * y + (1 - COEF) * x
        out.append(y)
    return out


def draw() -> str:
    c = Canvas(640, 400)
    PLOT.frame(c, decade_ticks(range(-3, 0)), decade_ticks(range(-3, 1)),
               "frecuencia (ciclos por muestra)", "densidad unilateral")
    level = exponent(INPUT_DENSITY)
    PLOT.curve(c, [(PLOT.x_range[0], level), (PLOT.x_range[1], level)], color=MUTE, width=THIN)
    spectrum = welch(output(), 1.0, SEGMENT)
    points = log_log(zip(spectrum.freqs, spectrum.density, strict=True))
    PLOT.curve(c, thinned(points, LOG_STEP), color=BLUE)
    theory = [(f, INPUT_DENSITY * rc_gain2(f, COEF)) for f in logspace(1e-3, 0.5, 200)]
    PLOT.curve(c, log_log(theory), color=INK, dashed=True)
    legend(c, PLOT.left + 20, PLOT.bottom - 70, [
        ("entrada: ruido blanco", MUTE), ("salida, Welch", BLUE), ("2·|H(f)|²", INK),
    ], backdrop=True)
    return c.render()
