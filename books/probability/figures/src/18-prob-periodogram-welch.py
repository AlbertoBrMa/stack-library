"""Capítulo 18: periodograma de una FFT frente a Welch, con ruido blanco de sigma = 1 (fs = 1)."""

from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import exponent
from figures.plot_axes import Plot, ticks
from figures.prob_plot import rng
from figures.prob_proc_model import white
from figures.prob_proc_spectrum import Spectrum, periodogram, welch
from figures.style import BLUE, INK, MUTE, THIN
from figures.svg import Canvas

SAMPLES: Final = 65536
SINGLE: Final = 4096          # las muestras del periodograma que se dibuja
SEGMENT: Final = 256
TRUE_DENSITY: Final = 2.0     # unilateral, σ² = 1 y fs = 1
DB_PER_DECADE: Final = 10.0
PLOT: Final = Plot(64.0, 30.0, 540.0, 280.0, (0.0, 0.5), (-25.0, 12.0))


def decibels(spectrum: Spectrum) -> list[tuple[float, float]]:
    return [(f, DB_PER_DECADE * exponent(g)) for f, g in zip(spectrum.freqs, spectrum.density,
                                                             strict=True)]


def draw() -> str:
    c = Canvas(640, 380)
    noise = white(SAMPLES, rng())
    PLOT.frame(c, ticks([0, 0.1, 0.2, 0.3, 0.4, 0.5], 1), ticks([-20, -10, 0, 10]),
               "frecuencia (ciclos por muestra)", "densidad unilateral (dB)")
    PLOT.curve(c, decibels(periodogram(noise[:SINGLE], 1.0)), color=MUTE, width=THIN)
    averaged = welch(noise, 1.0, SEGMENT)
    PLOT.curve(c, decibels(averaged), color=BLUE)
    level = DB_PER_DECADE * exponent(TRUE_DENSITY)
    PLOT.curve(c, [(0.0, level), (0.5, level)], color=INK, dashed=True)
    legend(c, PLOT.left + 250, PLOT.bottom - 50, [
        (f"periodograma de {SINGLE} muestras", MUTE),
        (f"Welch: {averaged.segments} trozos de {SEGMENT}", BLUE),
    ], backdrop=True)
    return c.render()
