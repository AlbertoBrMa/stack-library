"""Capítulo 11: la región de atracción del generador contra el nudo infinito, con D = 3."""

import math
from collections.abc import Sequence
from typing import Final

from figures.calc_common import dot
from figures.em_fields import Grid
from figures.ode_phase import orbit, orbits, separatrices
from figures.ode_phase_model import (
    GEN_D,
    GEN_FREQ,
    GEN_H,
    GEN_PM,
    GEN_PMAX,
    generator,
    generator_equilibria,
)
from figures.ode_plot import Point, direction_field, equilibrium, steady, trajectory
from figures.plot_axes import Plot, decimal, ticks
from figures.style import INK, MUTE, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(60, 30, 580, 300, (0.0, 200.0), (-12.0, 12.0))
FIELD: Final = Grid(10.0, 190.0, -10.5, 10.5, 10, 8)
STEP: Final = 0.002
BRANCH_STEPS: Final = 900
INSIDE_STARTS: Final = ((60.0, 8.0), (120.0, -7.0))       # (grados, rad/s)
OUTSIDE_SPEED: Final = 9.4
ORBIT_STEPS: Final = 2500
ARROW_AT: Final = 0.04


def _deg(path: Sequence[Point]) -> list[Point]:
    return [(math.degrees(d), w) for d, w in path]


def _energy_bound() -> float:
    d0, du = generator_equilibria()
    ws = 2 * math.pi * GEN_FREQ

    def w(delta: float) -> float:
        return -GEN_PM * delta - GEN_PMAX * math.cos(delta)

    return steady(math.sqrt((w(du) - w(d0)) * ws / GEN_H))


def draw() -> str:
    c = Canvas(680, 390)
    system = generator(GEN_D)
    d0, du = generator_equilibria()
    branches = separatrices(system, (du, 0.0), STEP, BRANCH_STEPS)
    stable = [_deg(p) for is_stable, p in branches if is_stable]
    AX.frame(c, ticks((0, 50, 100, 150, 200)), ticks((-12, -6, 0, 6, 12)),
             "ángulo del rotor δ (°)", "Δω (rad/s)")
    direction_field(c, AX, lambda x, y: system(0.0, (math.radians(x), y)), FIELD)
    for path in stable:
        trajectory(c, AX, path, color=YEL)
    for is_stable, path in branches:
        if not is_stable:
            trajectory(c, AX, _deg(path), color=MUTE, dashed=True)
    inside = [_deg(orbit(system, (math.radians(a), w), STEP, ORBIT_STEPS))
              for a, w in INSIDE_STARTS]
    orbits(c, AX, inside, arrow_at=ARROW_AT)
    escape = _deg(orbit(system, (d0, OUTSIDE_SPEED), STEP, ORBIT_STEPS))
    trajectory(c, AX, escape, color=YEL, dashed=True, arrow_at=0.1)
    equilibrium(c, AX, (math.degrees(d0), 0.0), stable=True)
    equilibrium(c, AX, (math.degrees(du), 0.0), stable=False)
    bound = _energy_bound()
    x0 = math.degrees(d0)
    c.line([AX.px(x0, 0.0), AX.px(x0, bound)], color=INK, width=THIN, dashed=True)
    dot(AX, c, x0, bound, color=INK)
    AX.label(c, x0 - 28, bound - 1.3, f"energía: {decimal(bound, 1)}")
    return c.render()
