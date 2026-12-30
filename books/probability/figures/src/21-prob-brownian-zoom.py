"""Capítulo 21: una trayectoria browniana y dos ampliaciones (10 en t, raíz de 10 en altura)."""

import itertools
import math
import statistics
from typing import Final

from figures.calc_func import title
from figures.ode_plot import steady
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import rng
from figures.style import BLUE, INK, Tone
from figures.svg import Canvas

STEPS: Final = 20_000
ZOOM: Final = 10
WINDOWS: Final = ((0.0, 1.0), (0.4, 0.5), (0.45, 0.46))
POINTS: Final = 200           # vértices dibujados en cada viñeta
HALF_HEIGHT: Final = 1.2      # media altura de la primera viñeta
LEFT, WIDTH, HEIGHT, GAP = 64.0, 540.0, 130.0, 64.0
FRAME: Final = Tone("none", INK)


def path() -> list[float]:
    gen, root_dt = rng(), math.sqrt(1 / STEPS)
    return [0.0, *itertools.accumulate(gen.gauss(0, root_dt) for _ in range(STEPS))]


def window_points(w: list[float], window: tuple[float, float]) -> list[tuple[float, float]]:
    first, last = (round(t * STEPS) for t in window)
    stride = max(1, (last - first) // POINTS)
    return [(k / STEPS, steady(w[k])) for k in range(first, last + 1, stride)]


def panel_plot(k: int, points: list[tuple[float, float]]) -> Plot:
    center = statistics.fmean(y for _, y in points)
    half = HALF_HEIGHT / math.sqrt(ZOOM) ** k
    top = 34 + k * (HEIGHT + GAP)
    return Plot(LEFT, top, WIDTH, HEIGHT, WINDOWS[k], (center - half, center + half))


def draw() -> str:
    c = Canvas(640, 3 * HEIGHT + 2 * GAP + 80)
    w = path()
    panels = [window_points(w, window) for window in WINDOWS]
    plots = [panel_plot(k, points) for k, points in enumerate(panels)]
    for k, (ax, points) in enumerate(zip(plots, panels, strict=True)):
        a, b = WINDOWS[k]
        ax.frame(c, ticks([a + (b - a) * j / 5 for j in range(6)], k + 1), [], "t", "")
        ax.curve(c, points, color=BLUE)
        title(c, LEFT, ax.top - 16, f"de t = {decimal(a)} a {decimal(b)}")
        if k + 1 < len(plots):
            nxt = plots[k + 1]
            (x0, x1), (y0, y1) = nxt.x_range, nxt.y_range
            c.rect(ax.x(x0), ax.y(y1), ax.x(x1) - ax.x(x0), ax.y(y0) - ax.y(y1), tone=FRAME,
                   radius=0)
    return c.render()
