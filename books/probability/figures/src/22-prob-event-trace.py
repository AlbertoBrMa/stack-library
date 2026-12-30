"""Capítulo 22: traza de las doce primeras peticiones de una M/M/2 y su N(t)."""

from typing import Final

from figures.plot_axes import Plot, ticks
from figures.prob_est_queue_model import MEAN_SERVICE
from figures.prob_est_sim import Run, exponential, poisson, simulate
from figures.rel_stats import steps
from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

MS: Final = 1000.0
CUSTOMERS: Final = 12
ARRIVAL_RATE: Final = 160.0          # peticiones por segundo, para los dos servidores
AX: Final = Plot(100, 225, 540, 140, (0.0, 85.0), (0.0, 4.0))
ARRIVALS_Y: Final = 40
QUEUE_Y: Final = 80
SERVER_Y: Final = (120, 160)
BAR_H: Final = 24
TICK_H: Final = 10
NAME: Final = TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE)
SMALL: Final = TextStyle(size=SMALL_SIZE, mono=True)


def arrivals_row(c: Canvas, run: Run) -> None:
    c.text(AX.left - 10, ARRIVALS_Y, "llegadas", NAME)
    c.line([(AX.left, ARRIVALS_Y), (AX.right, ARRIVALS_Y)], color=MUTE, width=THIN)
    for k, t in enumerate(run.arrived):
        x = AX.x(t * MS)
        c.line([(x, ARRIVALS_Y - TICK_H), (x, ARRIVALS_Y)], color=BLUE)
        c.text(x, ARRIVALS_Y - TICK_H - 9, str(k), SMALL)


def queue_row(c: Canvas, run: Run) -> None:
    c.text(AX.left - 10, QUEUE_Y, "en cola", NAME)
    for k in range(len(run.arrived)):
        if run.started[k] > run.arrived[k]:
            xa, xs = AX.x(run.arrived[k] * MS), AX.x(run.started[k] * MS)
            c.line([(xa, QUEUE_Y), (xs, QUEUE_Y)], color=YEL, width=3)
            c.text((xa + xs) / 2, QUEUE_Y - 12, str(k), SMALL)


def servers_rows(c: Canvas, run: Run) -> None:
    for s, y in enumerate(SERVER_Y):
        c.text(AX.left - 10, y, f"servidor {s}", NAME)
    for k in range(len(run.arrived)):
        y = SERVER_Y[run.server[k]]
        x0, x1 = AX.x(run.started[k] * MS), AX.x(run.departed[k] * MS)
        c.rect(x0, y - BAR_H / 2, x1 - x0, BAR_H, tone=ACCENT, radius=3)
        if x1 - x0 > SMALL_SIZE:
            c.text((x0 + x1) / 2, y, str(k), SMALL)


def occupancy(c: Canvas, run: Run) -> None:
    changes = sorted([(t, 1) for t in run.arrived] + [(t, -1) for t in run.departed])
    level, times, values = 0, [], []
    for t, delta in changes:
        level += delta
        times.append(t * MS)
        values.append(float(level))
    steps(c, AX, times, values, start=(0.0, 0.0), end=AX.x_range[1], color=BLUE)


def draw() -> str:
    c = Canvas(660, 435)
    run = simulate(poisson(ARRIVAL_RATE), exponential(MEAN_SERVICE), servers=2, customers=CUSTOMERS)
    arrivals_row(c, run)
    queue_row(c, run)
    servers_rows(c, run)
    AX.frame(c, ticks((0, 20, 40, 60, 80)), ticks((0, 1, 2, 3, 4)), "tiempo (ms)",
             "peticiones dentro N(t)")
    occupancy(c, run)
    return c.render()
