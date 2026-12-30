"""Capítulo 11: el péndulo sin rozamiento, con libraciones, rotaciones y separatriz."""

import math
from collections.abc import Callable
from typing import Final

from figures.em_fields import Grid
from figures.ode_model_ref import GRAVITY, PENDULUM_LENGTH, pendulum
from figures.ode_phase import orbit, orbits
from figures.ode_plot import Point, direction_field, equilibrium, steady, trajectory
from figures.plot_axes import Plot, sample, ticks
from figures.style import YEL
from figures.svg import Canvas

TWO_PI: Final = 2 * math.pi
AX: Final = Plot(60, 30, 590, 300, (-TWO_PI, TWO_PI), (-8.0, 8.0))
FIELD: Final = Grid(-5.9, 5.9, -7.2, 7.2, 15, 9)
MINUS: Final = "\N{MINUS SIGN}"
ANGLE_TICKS: Final = ((-TWO_PI, f"{MINUS}2π"), (-math.pi, f"{MINUS}π"), (0.0, "0"),
                      (math.pi, "π"), (TWO_PI, "2π"))
LIBRATION_SPEEDS: Final = (2.0, 4.0, 5.6)        # rad/s al pasar por abajo
ROTATION_SPEEDS: Final = (7.0, 7.8)
STEP: Final = 0.002
LIBRATION_STEPS: Final = 1600                   # 3,2 s: más de un periodo con 5,6 rad/s
ROTATION_STEPS: Final = 3000
SEPARATRIX_STEPS: Final = 120
ARROW_AT: Final = 0.2


def _separatrix_speed(theta: float) -> float:
    return steady(2 * math.sqrt(GRAVITY / PENDULUM_LENGTH) * math.cos(theta / 2))


def _speed_around(centre: float) -> Callable[[float], float]:
    def speed(theta: float) -> float:
        return _separatrix_speed(theta - centre)

    return speed


def _separatrices(c: Canvas) -> None:
    for centre in (-TWO_PI, 0.0, TWO_PI):
        arc = sample(_speed_around(centre), centre - math.pi, centre + math.pi, SEPARATRIX_STEPS)
        for sign in (1.0, -1.0):
            trajectory(c, AX, [(th, sign * w) for th, w in arc], color=YEL)


def _librations() -> list[list[Point]]:
    return [orbit(pendulum, (centre, w), STEP, LIBRATION_STEPS)
            for centre in (-TWO_PI, 0.0, TWO_PI) for w in LIBRATION_SPEEDS]


def _rotations() -> list[list[Point]]:
    starts = [(-TWO_PI - 0.5, w) for w in ROTATION_SPEEDS]
    starts += [(TWO_PI + 0.5, -w) for w in ROTATION_SPEEDS]
    return [orbit(pendulum, start, STEP, ROTATION_STEPS) for start in starts]


def draw() -> str:
    c = Canvas(680, 390)
    AX.frame(c, list(ANGLE_TICKS), ticks((-8, -4, 0, 4, 8)), "ángulo θ (rad)",
             "velocidad angular ω (rad/s)")
    direction_field(c, AX, lambda x, y: pendulum(0.0, (x, y))[:2], FIELD)
    _separatrices(c)
    orbits(c, AX, _librations(), arrow_at=ARROW_AT)
    orbits(c, AX, _rotations(), arrow_at=ARROW_AT)
    for k in range(-2, 3):
        equilibrium(c, AX, (k * math.pi, 0.0), stable=k % 2 == 0)
    return c.render()
