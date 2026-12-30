"""Capítulo 13: residuos de la Pt100 ajustada con una recta y con el modelo de segundo grado."""

from typing import Final

from figures.calc_common import dots
from figures.la_space_model import SIGMA, pt100_measurements, pt100_temps, residuals
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

LEFT: Final = 70
WIDTH: Final = 470
HEIGHT: Final = 150
SPAN: Final = (-0.45, 0.45)
X_RANGE: Final = (-5.0, 205.0)
Y_TICKS: Final = (-0.4, -0.2, 0.0, 0.2, 0.4)
PANELS: Final = ((30, 1, "recta: los residuos tienen forma", YEL),
                 (250, 2, "segundo grado: los residuos son ruido", BLUE))


def _panel(c: Canvas, top: float, degree: int, title: str, color: str) -> None:
    ax = Plot(LEFT, top, WIDTH, HEIGHT, X_RANGE, SPAN)
    lo, hi = ax.px(X_RANGE[0], SIGMA), ax.px(X_RANGE[1], -SIGMA)
    c.polygon([lo, (hi[0], lo[1]), hi, (lo[0], hi[1])], fill=BLUE_BG)
    ax.frame(c, ticks((0, 50, 100, 150, 200)), ticks(Y_TICKS, 1), "T (°C)", "residuo (Ω)")
    ax.curve(c, [(X_RANGE[0], 0.0), (X_RANGE[1], 0.0)], color=MUTE, dashed=True)
    ts = pt100_temps()
    dots(ax, c, list(zip(ts, residuals(ts, pt100_measurements(), degree), strict=True)),
         color=color)
    ax.label(c, X_RANGE[0], SPAN[1] - 0.05, title, INK)


def draw() -> str:
    c = Canvas(580, 470)
    for top, degree, title, color in PANELS:
        _panel(c, top, degree, title, color)
    return c.render()
