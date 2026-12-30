"""Capítulo 18: ruido blanco, rosa y marrón; trazas y densidades de Welch en ejes logarítmicos."""

import statistics
from collections.abc import Sequence
from typing import Final

from figures.calc_func import title
from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.plot_axes import Plot, decimal
from figures.prob_plot import indexed
from figures.prob_proc_model import colored_noises
from figures.prob_proc_plot import log_log, thinned
from figures.prob_proc_spectrum import welch
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

LOG_STEP: Final = 0.004      # décadas entre puntos dibujados

SEGMENT: Final = 4096
SHOWN: Final = 1000
TRACE_H, TRACE_GAP = 70.0, 26.0
LEFT, WIDTH = 70.0, 520.0
ANCHOR: Final = 0.01          # frecuencia donde se apoyan las rectas de pendiente teórica
COLORS: Final = (("blanco", BLUE, 0), ("rosa", YEL, -1), ("marrón", MUTE, -2))
SPECTRUM: Final = Plot(LEFT, 340.0, WIDTH, 260.0, (-3.7, -0.3), (-1.5, 7.0))


def standardized(part: Sequence[float]) -> list[float]:
    mean, sd = statistics.fmean(part), statistics.pstdev(part)
    return [(v - mean) / sd for v in part]


def traces(c: Canvas) -> None:
    for k, ((name, color, _), x) in enumerate(zip(COLORS, colored_noises(), strict=True)):
        top = 40 + k * (TRACE_H + TRACE_GAP)
        ax = Plot(LEFT, top, WIDTH, TRACE_H, (0.0, float(SHOWN)), (-3.5, 3.5))
        ax.curve(c, indexed(standardized(x[:SHOWN])), color=color, width=THIN)
        title(c, LEFT, top - 8, name)


def spectra(c: Canvas) -> None:
    SPECTRUM.frame(c, decade_ticks(range(-3, 0)), decade_ticks(range(-1, 8)),
                   "frecuencia (ciclos por muestra)", "densidad unilateral")
    for (_, color, slope), x in zip(COLORS, colored_noises(), strict=True):
        spectrum = welch(x, 1.0, SEGMENT)
        points = thinned(log_log(zip(spectrum.freqs, spectrum.density, strict=True)), LOG_STEP)
        SPECTRUM.curve(c, points, color=color, width=THIN)
        anchor = min(points, key=lambda p: abs(p[0] - exponent(ANCHOR)))
        ends = [(x0, anchor[1] + slope * (x0 - anchor[0])) for x0 in SPECTRUM.x_range]
        SPECTRUM.curve(c, ends, color=INK, dashed=True, width=THIN)
    legend(c, LEFT + WIDTH - 170, SPECTRUM.top + 14,
           [(f"{name}: pendiente {decimal(slope)}", color) for name, color, slope in COLORS],
           backdrop=True)


def draw() -> str:
    c = Canvas(640, 670)
    traces(c)
    spectra(c)
    return c.render()
