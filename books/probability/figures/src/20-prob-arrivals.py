"""Capítulo 20: llegadas de Poisson frente a periódicas, y la escalera N(t) frente a λ·t."""

from typing import Final

from figures.plot_axes import Plot, decimal, ticks
from figures.prob_est_queue_model import LAMBDA, arrivals
from figures.prob_plot import rng
from figures.rel_stats import steps
from figures.style import BLUE, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

SPAN: Final = 0.25                       # segundos
MS: Final = 1000.0
STRIP_LEFT: Final = 70
STRIP_WIDTH: Final = 560
STRIP_TICK: Final = 22
POISSON_Y: Final = 40
PERIODIC_Y: Final = 95
AX: Final = Plot(STRIP_LEFT, 150, STRIP_WIDTH, 220, (0.0, SPAN * MS), (0.0, 25.0))
LABEL: Final = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def strip(c: Canvas, y: float, times: list[float], color: str, title: str) -> None:
    c.text(STRIP_LEFT, y - STRIP_TICK / 2 - 12, title, LABEL)
    c.line([(STRIP_LEFT, y + STRIP_TICK / 2), (STRIP_LEFT + STRIP_WIDTH, y + STRIP_TICK / 2)],
           color=MUTE, width=THIN)
    for t in times:
        x = AX.x(t * MS)
        c.line([(x, y - STRIP_TICK / 2), (x, y + STRIP_TICK / 2)], color=color)


def draw() -> str:
    c = Canvas(660, 430)
    poisson = arrivals(LAMBDA, SPAN, rng())
    gap = 1 / LAMBDA
    periodic = [(k + 0.5) * gap for k in range(round(SPAN / gap))]
    strip(c, POISSON_Y, poisson, BLUE, f"Poisson, {decimal(LAMBDA)} por segundo")
    strip(c, PERIODIC_Y, periodic, YEL, f"periódico, cada {decimal(gap * MS)} ms")
    AX.frame(c, ticks((0, 50, 100, 150, 200, 250)), ticks((0, 5, 10, 15, 20, 25)),
             "tiempo (ms)", "llegadas N(t)")
    c.line([AX.px(0.0, 0.0), AX.px(SPAN * MS, LAMBDA * SPAN)], color=MUTE, width=THIN, dashed=True)
    AX.note(c, 228.0, 16.0, "λ·t", color=MUTE)
    times = [t * MS for t in poisson]
    steps(c, AX, times, [float(k + 1) for k in range(len(times))], start=(0.0, 0.0),
          end=SPAN * MS, color=BLUE)
    return c.render()
