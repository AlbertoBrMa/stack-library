"""Capítulo 22: un pico de carga por encima de la capacidad, sin límite y con 50 de capacidad."""

import bisect
from typing import Final

from figures.plot_axes import Plot, spaced, ticks
from figures.prob_est_queue_model import MEAN_SERVICE, MU
from figures.prob_est_sim import Run, exponential, simulate, varying_poisson
from figures.style import BLUE, MUTE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas

BASE: Final = 160.0
PEAK: Final = 240.0
SERVERS: Final = 2
CAPACITY: Final = SERVERS * MU       # dos servidores de 100 por segundo
PEAK_SPAN: Final = (20.0, 25.0)
LIMIT: Final = 50
CUSTOMERS: Final = 7000
WINDOW: Final = (15.0, 35.0)
GRID_STEPS: Final = 400
TOP: Final = Plot(70, 30, 560, 150, WINDOW, (0.0, 250.0))
BOTTOM: Final = Plot(70, 250, 560, 110, WINDOW, (0.0, 60.0))
SHADE: Final = Tone(YEL_BG, YEL_BG)


def rate(t: float) -> float:
    return PEAK if PEAK_SPAN[0] <= t < PEAK_SPAN[1] else BASE


def inside(run: Run, t: float) -> float:
    departed = sorted(run.departed)
    return float(bisect.bisect(run.arrived, t) - bisect.bisect(departed, t))


def panel(c: Canvas, ax: Plot, capacity: int | None, color: str, y_ticks: tuple[int, ...]) -> None:
    left, right = ax.x(PEAK_SPAN[0]), ax.x(PEAK_SPAN[1])
    c.rect(left, ax.top, right - left, ax.height, tone=SHADE, radius=0, width=0)
    ax.frame(c, ticks((15, 20, 25, 30, 35)), ticks(y_ticks), "tiempo (s)", "peticiones dentro")
    run = simulate(varying_poisson(rate, PEAK), exponential(MEAN_SERVICE), servers=SERVERS,
                   customers=CUSTOMERS, capacity=capacity)
    ax.curve(c, [(t, inside(run, t)) for t in spaced(*WINDOW, GRID_STEPS)], color=color)


def fluid(ax: Plot, c: Canvas) -> None:
    excess = (PEAK - CAPACITY) * (PEAK_SPAN[1] - PEAK_SPAN[0])
    drained = PEAK_SPAN[1] + excess / (CAPACITY - BASE)
    points = [(WINDOW[0], 0.0), (PEAK_SPAN[0], 0.0), (PEAK_SPAN[1], excess), (drained, 0.0),
              (WINDOW[1], 0.0)]
    ax.curve(c, points, color=MUTE, dashed=True, width=THIN)


def draw() -> str:
    c = Canvas(660, 430)
    panel(c, TOP, None, BLUE, (0, 50, 100, 150, 200, 250))
    fluid(TOP, c)
    TOP.label(c, 30.5, 200.0, "sin límite", color=BLUE)
    TOP.label(c, 30.5, 160.0, "modelo de fluidos", color=MUTE)
    panel(c, BOTTOM, LIMIT, YEL, (0, 20, 40, 60))
    c.line([BOTTOM.px(WINDOW[0], LIMIT), BOTTOM.px(WINDOW[1], LIMIT)], color=MUTE, width=THIN)
    BOTTOM.label(c, 30.5, 35.0, f"capacidad {LIMIT}", color=YEL)
    return c.render()
