"""Capítulo 13: cien intervalos del 95 % para la tensión de la referencia."""

from typing import Final

from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import scatter
from figures.prob_stat_ci_model import coverage_intervals
from figures.prob_stat_model import REF_MU
from figures.style import BLUE, INK, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(80, 30, 540, 260, (0.0, 101.0), (2.476, 2.524))
MISS_WIDTH: Final = 3.0
DOT_R: Final = 1.8
LABEL_RISE: Final = 0.021        # V por encima de la referencia


def draw() -> str:
    c = Canvas(650, 350)
    AX.frame(c, ticks((1, 20, 40, 60, 80, 100)), ticks((2.48, 2.49, 2.5, 2.51, 2.52), digits=3),
             "experimento", "tensión (V)")
    c.line([AX.px(0.0, REF_MU), AX.px(AX.x_range[1], REF_MU)], color=INK, width=THIN)
    centres: dict[str, list[tuple[float, float]]] = {BLUE: [], YEL: []}
    for k, (lo, hi) in enumerate(coverage_intervals(), start=1):
        hit = lo <= REF_MU <= hi
        color = BLUE if hit else YEL
        c.line([AX.px(k, lo), AX.px(k, hi)], color=color, width=THIN if hit else MISS_WIDTH)
        centres[color].append((float(k), (lo + hi) / 2))
    for color, points in centres.items():
        scatter(c, AX, points, color=color, radius=DOT_R)
    AX.label(c, 2.0, REF_MU + LABEL_RISE,
             f"en amarillo, los que no contienen {decimal(REF_MU, 3)} V")
    return c.render()
