"""Capítulo 10: trayectorias de la media de uniformes (convergen) y de Cauchy (no convergen)."""

import math
import random
from collections.abc import Callable
from typing import Final

from figures.calc_func import title
from figures.la_logplot import decade_ticks, exponent
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.prob_plot import rng
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

PATHS: Final = 5
DECADES: Final = 5
MAX_N: Final = 10**DECADES
MARKS_PER_DECADE: Final = 40
UNIFORM_SIGMA: Final = math.sqrt(1 / 12)
FUNNEL: Final = 2.0
CAUCHY_SPAN: Final = 10.0

type Draw = Callable[[random.Random], float]


def cauchy(azar: random.Random) -> float:
    return steady(math.tan(math.pi * (azar.random() - 0.5)))


def marks() -> set[int]:
    """Valores de n repartidos por igual en escala logarítmica, más los primeros enteros."""
    steps = DECADES * MARKS_PER_DECADE
    return {round(10 ** (DECADES * k / steps)) for k in range(steps + 1)}


def running_mean(draw: Draw, azar: random.Random) -> list[tuple[float, float]]:
    wanted, total, path = marks(), 0.0, []
    for n in range(1, MAX_N + 1):
        total += draw(azar)
        if n in wanted:
            path.append((exponent(n), total / n))
    return path


def panel(c: Canvas, top: float, draw: Draw, span: tuple[float, float], color: str) -> Plot:
    ax = Plot(80, top, 520, 190, (0.0, float(DECADES)), span)
    azar = rng()
    for _ in range(PATHS):
        ax.curve(c, running_mean(draw, azar), color=color, width=1.2)
    return ax


def draw() -> str:
    c = Canvas(640, 560)
    up = panel(c, 40, lambda a: a.random(), (0.0, 1.0), BLUE)
    up.frame(c, [], ticks([0, 0.25, 0.5, 0.75, 1], 2), "", "")
    up.curve(c, [(0.0, 0.5), (float(DECADES), 0.5)], color=MUTE, dashed=True)
    for sign in (-1, 1):
        funnel = [(exponent(n), 0.5 + sign * FUNNEL * UNIFORM_SIGMA / math.sqrt(n))
                  for n in (10 ** e for e in spaced(0.0, DECADES, 100))]
        up.curve(c, funnel, color=MUTE, width=1.0)
    title(c, 80, 20, "Media de n uniformes en [0, 1], con 0,5 ± 2σ/√n")  # noqa: RUF001
    down = panel(c, 300, cauchy, (-CAUCHY_SPAN, CAUCHY_SPAN), YEL)
    down.frame(c, decade_ticks(range(DECADES + 1)), ticks([-10, -5, 0, 5, 10]),
               "n (escala logarítmica)", "")
    title(c, 80, 280, "Media de n variables de Cauchy")
    return c.render()
