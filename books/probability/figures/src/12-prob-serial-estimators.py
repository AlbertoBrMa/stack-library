"""Capítulo 12: los tres estimadores del número de placas a partir de diez números de serie."""

import math
from statistics import fmean
from typing import Final

from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import density_histogram
from figures.prob_stat_model import SERIAL_TOTAL, serial_estimates
from figures.style import INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

LEFT: Final = 70
WIDTH: Final = 540
HEIGHT: Final = 95
GAP: Final = 135
X_RANGE: Final = (400.5, 1600.5)     # bordes de clase en …,5: el 1000 y el 1099 no caen en uno
Y_TOP: Final = 12.0           # densidad por mil placas
BINS: Final = 60
PER_MILLE: Final = 1000
TITLES: Final = {
    "momentos": "momentos: 2·x̄ \N{MINUS SIGN} 1",
    "máximo": "máximo visto: m",
    "corregido": "corregido: m·(1 + 1/k) \N{MINUS SIGN} 1",
}


def _panel(c: Canvas, top: float, title: str, values: list[float], *, last: bool) -> None:
    ax = Plot(LEFT, top, WIDTH, HEIGHT, X_RANGE, (0.0, Y_TOP))
    x_label = "número estimado de placas" if last else ""
    ax.frame(c, ticks((400, 600, 800, 1000, 1200, 1400, 1600)), ticks((0, 5, 10)), x_label, "")
    density_histogram(ax, c, values, BINS, scale=PER_MILLE)
    c.line([ax.px(SERIAL_TOTAL, 0.0), ax.px(SERIAL_TOTAL, Y_TOP)], color=INK, width=THIN)
    bias = fmean(values) - SERIAL_TOTAL
    rmse = math.sqrt(fmean([(v - SERIAL_TOTAL) ** 2 for v in values]))
    ax.label(c, X_RANGE[0], Y_TOP * 0.92, title)
    ax.label(c, 1230.0, Y_TOP * 0.92, f"sesgo {decimal(bias, 0)}, √ECM {decimal(rmse, 0)}")


def draw() -> str:
    c = Canvas(640, 450)
    note = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(LEFT, 14, "densidad (por mil placas)", note)
    estimates = serial_estimates()
    for k, (name, values) in enumerate(estimates.items()):
        _panel(c, 30 + k * GAP, TITLES[name], values, last=k == len(estimates) - 1)
    return c.render()
