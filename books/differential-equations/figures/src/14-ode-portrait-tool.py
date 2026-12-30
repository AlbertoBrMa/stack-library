"""Capítulo 14: el retrato de fase del modelo de competencia que dibuja la herramienta."""

import math
from typing import Final

from figures.em_fields import Grid
from figures.ode_phase import orbit, orbits, separatrices
from figures.ode_phase_model import competition
from figures.ode_plot import Point, direction_field, equilibrium, trajectory
from figures.plot_axes import Plot, ticks
from figures.style import INK, YEL
from figures.svg import Canvas

AX: Final = Plot(60, 30, 510, 300, (-0.5, 3.5), (-0.5, 2.5))
FIELD: Final = Grid(-0.35, 3.35, -0.35, 2.35, 13, 9)
SADDLE: Final = (1.0, 1.0)
STABLE_NODES: Final = ((3.0, 0.0), (0.0, 2.0))
SOURCE: Final = (0.0, 0.0)
SEEDS: Final = ((0.2, 0.1), (3.0, 2.0), (0.5, 2.3), (3.3, 0.3), (2.0, 2.4), (0.1, 0.6), (1.4, 0.05))
STEP: Final = 0.01
STEPS: Final = 3000
ARROW_AT: Final = 0.5
SPACING: Final = 0.01          # separación mínima entre puntos: la flecha va a media longitud


def _inside(path: list[Point]) -> list[Point]:
    """Corta la órbita al salir de la caja (hacia atrás, x' = -x² explota en tiempo finito)."""
    (x0, x1), (y0, y1) = AX.x_range, AX.y_range
    for k, (x, y) in enumerate(path):
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return path[: k + 1]
    return path


def _even(path: list[Point]) -> list[Point]:
    """Quita los puntos amontonados junto a los equilibrios (allí la órbita apenas avanza)."""
    kept = [path[0]]
    for point in path[1:]:
        if math.dist(point, kept[-1]) >= SPACING:
            kept.append(point)
    return kept


def _seed_paths() -> list[list[Point]]:
    paths = []
    for seed in SEEDS:
        back = _inside(orbit(competition, seed, -STEP, STEPS))
        ahead = _inside(orbit(competition, seed, STEP, STEPS))
        paths.append(_even([*reversed(back), seed, *ahead]))
    return paths


def _separatrices(c: Canvas) -> None:
    for stable, path in separatrices(competition, SADDLE, STEP, STEPS):
        path = _inside(path)
        if stable:                  # integrada hacia atrás: se da la vuelta para que la flecha
            path = path[::-1]       # apunte en el sentido del tiempo, hacia la silla
        trajectory(c, AX, _even(path), color=YEL if stable else INK, arrow_at=ARROW_AT)


def draw() -> str:
    c = Canvas(600, 390)
    AX.frame(c, ticks((0, 1, 2, 3)), ticks((0, 1, 2)), "especie x", "especie y")
    direction_field(c, AX, lambda x, y: competition(0.0, (x, y)), FIELD)
    orbits(c, AX, _seed_paths(), arrow_at=ARROW_AT)
    _separatrices(c)
    for node in STABLE_NODES:
        equilibrium(c, AX, node, stable=True)
    equilibrium(c, AX, SOURCE, stable=False)
    equilibrium(c, AX, SADDLE, stable=False)
    return c.render()
