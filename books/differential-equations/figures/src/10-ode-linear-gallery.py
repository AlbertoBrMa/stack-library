"""Capítulo 10: los seis tipos de equilibrio de x' = A·x, con su campo y sus trayectorias."""

import math
from dataclasses import dataclass
from typing import Final

from figures.calc_func import title
from figures.em_fields import Grid
from figures.ode_phase import Matrix2, eigen_line, linear, orbit, orbits, real_eigen
from figures.ode_phase_model import CENTER, FOCUS, JORDAN, NODE, SADDLE, STAR
from figures.ode_plot import Point, direction_field, equilibrium
from figures.plot_axes import Plot, ticks
from figures.svg import Canvas

SPAN: Final = 2.0
SIZE: Final = 160.0
COLUMNS: Final = (50.0, 270.0, 490.0)
ROWS: Final = (50.0, 290.0)
FIELD: Final = Grid(-1.71, 1.71, -1.71, 1.71, 7, 7)
RIM: Final = 2.6                     # radio de los puntos de salida, fuera de la ventana
ARROW_AT: Final = 0.12
TITLE_GAP: Final = 30.0
BOTH_ARROW_AT: Final = 0.62


@dataclass(frozen=True)
class Panel:
    name: str
    matrix: Matrix2
    starts: tuple[Point, ...]
    h: float
    steps: int
    stable: bool = True
    both_ways: bool = False


def _ring(count: int, phase: float = 0.0) -> tuple[Point, ...]:
    return tuple((round(RIM * math.cos(phase + 2 * math.pi * k / count), 6),
                  round(RIM * math.sin(phase + 2 * math.pi * k / count), 6)) for k in range(count))


PANELS: Final = (
    Panel("Nodo estable", NODE, _ring(10, 0.3), 0.01, 400),
    Panel("Silla", SADDLE, ((0.25, 0.0), (-0.25, 0.0), (0.0, 0.25), (0.0, -0.25), (0.8, 0.0),
                            (-0.8, 0.0), (0.0, 0.8), (0.0, -0.8)), 0.01, 150, stable=False,
          both_ways=True),
    Panel("Foco estable", FOCUS, ((1.95, 0.9), (-1.95, -0.9), (1.95, -1.9), (-1.95, 1.9)),
          0.01, 600),
    Panel("Centro", CENTER, ((0.5, 0.0), (1.0, 0.0), (1.5, 0.0), (1.9, 0.0)), 0.005, 660,
          stable=False),
    Panel("Nodo degenerado", JORDAN, ((-1.9, 1.9), (1.9, -1.9), (0.0, 1.9), (0.0, -1.9),
                                      (1.9, 1.0), (-1.9, -1.0), (1.9, 1.9), (-1.9, -1.9)),
          0.01, 400),
    Panel("Nodo estrella", STAR, _ring(12), 0.01, 300),
)


def _panel(c: Canvas, left: float, top: float, panel: Panel) -> None:
    ax = Plot(left, top, SIZE, SIZE, (-SPAN, SPAN), (-SPAN, SPAN))
    title(c, left, top - TITLE_GAP, panel.name)
    ax.frame(c, ticks((-2, 0, 2)), ticks((-2, 0, 2)), "x", "y", tick_gap=14)
    system = linear(panel.matrix)
    direction_field(c, ax, lambda x, y: system(0.0, (x, y)), FIELD)
    if panel.matrix != STAR:
        for _lam, vector in real_eigen(panel.matrix):
            eigen_line(c, ax, (0.0, 0.0), vector)
    paths = [orbit(system, start, panel.h, panel.steps) for start in panel.starts]
    if panel.both_ways:
        pasts = [orbit(system, start, -panel.h, panel.steps)[::-1] for start in panel.starts]
        paths = [past + path[1:] for past, path in zip(pasts, paths, strict=True)]
    orbits(c, ax, paths, arrow_at=BOTH_ARROW_AT if panel.both_ways else ARROW_AT)
    equilibrium(c, ax, (0.0, 0.0), stable=panel.stable)


def draw() -> str:
    c = Canvas(680, 510)
    for k, panel in enumerate(PANELS):
        _panel(c, COLUMNS[k % 3], ROWS[k // 3], panel)
    return c.render()
