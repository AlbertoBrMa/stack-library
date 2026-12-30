"""Capítulo 19: desviación de Allan del ruido blanco, del rosa y del sensor con deriva."""

import itertools
import math
from collections.abc import Sequence
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.la_logplot import decade_ticks
from figures.plot_axes import Plot, logspace
from figures.prob_plot import rng
from figures.prob_proc_model import allan, colored_noises
from figures.prob_proc_plot import log_log
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

SENSOR_SAMPLES: Final = 2**17
WHITE_SIGMA, DRIFT_STEP = 1.0, 0.01
BLOCKS: Final = [2**k for k in range(13)]
SENSOR_BLOCKS: Final = [2**k for k in range(14)]
PLOT: Final = Plot(70.0, 30.0, 520.0, 300.0, (0.0, 4.0), (-2.0, 0.5))


def sensor() -> list[float]:
    """El sensor de la última sección del capítulo: deriva de paseo aleatorio más ruido blanco."""
    gen = rng()
    drift = list(itertools.accumulate(gen.gauss(0, DRIFT_STEP) for _ in range(SENSOR_SAMPLES)))
    return [d + gen.gauss(0, WHITE_SIGMA) for d in drift]


def sensor_theory(m: float) -> float:
    return math.sqrt(WHITE_SIGMA**2 / m + DRIFT_STEP**2 * m / 3)


def series(c: Canvas, x: Sequence[float], blocks: list[int], color: str) -> None:
    points = log_log((m, allan(x, m)) for m in blocks)
    PLOT.curve(c, points, color=color)
    dots(PLOT, c, points, color=color)


def draw() -> str:
    c = Canvas(640, 400)
    PLOT.frame(c, decade_ticks(range(5)), decade_ticks(range(-2, 1)),
               "muestras promediadas M", "desviación de Allan", x_grid=True)
    white, pink, _ = colored_noises()
    grid = logspace(1.0, 1e4, 120)
    PLOT.curve(c, log_log((m, 1 / math.sqrt(m)) for m in grid), color=INK, dashed=True,
               width=THIN)
    PLOT.curve(c, log_log((m, sensor_theory(m)) for m in grid), color=MUTE, dashed=True,
               width=THIN)
    series(c, white, BLOCKS, BLUE)
    series(c, pink, BLOCKS, YEL)
    series(c, sensor(), SENSOR_BLOCKS, MUTE)
    legend(c, PLOT.left + 20, PLOT.bottom - 70, [
        ("blanco (discontinua: 1/√M)", BLUE), ("rosa", YEL), ("sensor con deriva", MUTE),
    ], backdrop=True)
    return c.render()
