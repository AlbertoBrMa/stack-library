"""Capítulo 23: los espectros del AR(1) y del ruido, y la ganancia del filtro de Wiener."""

from typing import Final

from figures.la_logplot import decade_ticks, exponent
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.prob_est_wiener_model import NOISE_VAR, spectrum, wiener_gain
from figures.prob_proc_model import AR_COEF
from figures.style import BLUE, YEL
from figures.svg import Canvas

TOP: Final = Plot(70, 30, 560, 170, (0.0, 0.5), (-2.0, 2.0))
BOTTOM: Final = Plot(70, 270, 560, 130, (0.0, 0.5), (0.0, 1.0))
F_TICKS: Final = ticks((0, 0.1, 0.2, 0.3, 0.4, 0.5), digits=1)
F_NAME: Final = "frecuencia (ciclos por muestra)"
STEPS: Final = 250


def draw() -> str:
    c = Canvas(660, 470)
    TOP.frame(c, F_TICKS, decade_ticks(range(-2, 3)), F_NAME, "densidad espectral bilateral")
    freqs = spaced(0.0, 0.5, STEPS)
    TOP.curve(c, [(f, exponent(spectrum(f))) for f in freqs], color=BLUE)
    TOP.curve(c, [(0.0, exponent(NOISE_VAR)), (0.5, exponent(NOISE_VAR))], color=YEL)
    TOP.label(c, 0.2, -0.75, f"señal: AR(1) con a = {decimal(AR_COEF)}", color=BLUE)
    TOP.label(c, 0.3, 0.25, "ruido de medida", color=YEL)
    BOTTOM.frame(c, F_TICKS, ticks((0, 0.5, 1), digits=1), F_NAME,
                 "ganancia de Wiener S_X/(S_X + S_V)")
    BOTTOM.curve(c, [(f, wiener_gain(f)) for f in freqs], color=BLUE)
    return c.render()
