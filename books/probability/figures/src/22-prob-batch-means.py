"""Capítulo 22: los tiempos en el sistema de la M/M/1 de referencia y sus medias por lotes."""

import math
from typing import Final

from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_est_queue_model import LAMBDA, MEAN_SERVICE, MU, sojourn_theory
from figures.prob_est_sim import batch_means, exponential, poisson, simulate
from figures.prob_plot import indexed
from figures.prob_stat_ci_model import t_quantile
from figures.style import BLUE, BLUE_BG, MUTE, MUTED, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas

MS: Final = 1000.0
CUSTOMERS: Final = 100_000
BATCHES: Final = 20
DISCARD: Final = 0.1
EVERY: Final = 50                    # una de cada 50 peticiones en la serie
T_19: Final = round(t_quantile(0.975, BATCHES - 1), 3)   # 2,093, la tabla del capítulo 22
Z_95: Final = 1.96                   # el intervalo ingenuo del capítulo, con 1,96 a secas
SERIES: Final = Plot(70, 30, 560, 200, (0.0, float(CUSTOMERS)), (0.0, 500.0))
MEANS: Final = Plot(70, 300, 560, 160, (0.0, float(CUSTOMERS)), (30.0, 80.0))


def band(c: Canvas, ax: Plot, centre: float, half: float, tone: Tone) -> None:
    left, right = ax.x(DISCARD * CUSTOMERS), ax.right
    top, bottom = ax.y(centre + half), ax.y(centre - half)
    c.rect(left, top, right - left, bottom - top, tone=tone, radius=0, width=0)


def intervals(c: Canvas, sojourn: list[float], means: list[float]) -> tuple[float, float]:
    """Dibuja las dos bandas y devuelve sus semianchos en ms (lotes, ingenuo)."""
    data = sojourn[int(DISCARD * CUSTOMERS):]
    centre = sum(data) / len(data) * MS
    sd_all = math.sqrt(sum((x * MS - centre) ** 2 for x in data) / (len(data) - 1))
    sd_means = math.sqrt(sum((m * MS - centre) ** 2 for m in means) / (BATCHES - 1))
    batch = steady(T_19 * sd_means / math.sqrt(BATCHES))
    naive = steady(Z_95 * sd_all / math.sqrt(len(data)))
    band(c, MEANS, steady(centre), batch, Tone(BLUE_BG, BLUE_BG))
    band(c, MEANS, steady(centre), naive, Tone(YEL_BG, YEL))
    return batch, naive


def draw() -> str:
    c = Canvas(660, 530)
    sojourn = simulate(poisson(LAMBDA), exponential(MEAN_SERVICE), customers=CUSTOMERS).sojourn()
    warm = DISCARD * CUSTOMERS
    c.rect(SERIES.x(0.0), SERIES.top, SERIES.x(warm) - SERIES.x(0.0), SERIES.height, tone=MUTED,
           radius=0, width=0)
    x_ticks = ticks((0, 20_000, 40_000, 60_000, 80_000, 100_000))
    SERIES.frame(c, x_ticks, ticks((0, 100, 200, 300, 400, 500)), "número de la petición",
                 "tiempo en el sistema (ms)")
    in_ms = [s * MS for s in sojourn]
    SERIES.curve(c, indexed(in_ms, range(0, CUSTOMERS, EVERY)), color=MUTE, width=THIN)
    SERIES.label(c, 1500.0, 470.0, "calentamiento", color=MUTE)
    means = batch_means(sojourn, BATCHES, DISCARD)
    batch, naive = intervals(c, sojourn, means)
    MEANS.frame(c, x_ticks, ticks((30, 40, 50, 60, 70, 80)), "número de la petición",
                "medias por lotes (ms)")
    theory = sojourn_theory(LAMBDA / MU) * MS
    c.line([MEANS.px(warm, theory), MEANS.px(float(CUSTOMERS), theory)], color=YEL, dashed=True)
    size = (CUSTOMERS - warm) / BATCHES
    for k, m in enumerate(means):
        start = warm + k * size
        MEANS.curve(c, [(start, steady(m * MS)), (start + size, steady(m * MS))], color=BLUE,
                    width=3)
    MEANS.label(c, 31_000.0, 76.0, f"banda azul: intervalo por lotes, ±{decimal(batch, 2)} ms",
                color=BLUE)
    MEANS.label(c, 31_000.0, 34.0, f"banda amarilla: ingenuo, ±{decimal(naive, 2)} ms", color=YEL)
    return c.render()
