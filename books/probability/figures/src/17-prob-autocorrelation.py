"""Capítulo 17: autocorrelación estimada del ruido blanco y del AR(1), con 2000 muestras."""

import math
from typing import Final

from figures.calc_func import title
from figures.inst_plot import fill_area
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.prob_plot import rng
from figures.prob_proc_model import AR_COEF, AR_SIGMA_W, ar1, autocorrelation, white
from figures.style import BLUE, BLUE_BG, INK
from figures.svg import Canvas

DOT: Final = 2.5

SAMPLES: Final = 2000
LAGS: Final = 40
Z95: Final = 1.96
LEFT, WIDTH, HEIGHT, GAP = 60.0, 540.0, 150.0, 60.0


def estimates() -> tuple[list[float], list[float]]:
    gen = rng()
    noise = white(SAMPLES, gen)
    process = ar1(SAMPLES, AR_COEF, AR_SIGMA_W, gen)
    return autocorrelation(noise, LAGS), autocorrelation(process, LAGS)


def stems(ax: Plot, c: Canvas, values: list[float]) -> None:
    """Un palo desde cero hasta cada valor, con un punto en la punta."""
    tips = [ax.px(k, steady(v)) for k, v in enumerate(values)]
    for k, tip in enumerate(tips):
        c.line([ax.px(k, 0.0), tip], color=BLUE)
    c.dots(tips, DOT, color=BLUE)


def panel(c: Canvas, top: float, rho: list[float], name: str, *, theory: bool) -> None:
    ax = Plot(LEFT, top, WIDTH, HEIGHT, (0.0, float(LAGS)), (-0.2, 1.0))
    limit = Z95 / math.sqrt(SAMPLES)
    upper = [(0.0, limit), (float(LAGS), limit)]
    fill_area(c, ax, upper, [(x, -limit) for x, _ in upper], fill=BLUE_BG)
    ax.frame(c, ticks(range(0, LAGS + 1, 10)), ticks([0, 0.5, 1], 1),
             "retardo k" if theory else "", "")
    if theory:
        ax.curve(c, [(k, steady(AR_COEF**k)) for k in spaced(0.0, float(LAGS), 200)],
                 color=INK, dashed=True)
    stems(ax, c, rho)
    title(c, LEFT, top - 16, name)


def draw() -> str:
    c = Canvas(640, 2 * HEIGHT + GAP + 90)
    white_rho, ar_rho = estimates()
    panel(c, 34.0, white_rho, "ruido blanco: banda de ±1,96/√N", theory=False)
    a = decimal(AR_COEF)
    name = f"AR(1) con a = {a} y la curva {a}\N{MODIFIER LETTER SMALL K}"
    panel(c, 34.0 + HEIGHT + GAP, ar_rho, name, theory=True)
    return c.render()
