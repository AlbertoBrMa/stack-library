"""Capítulo 12: el ciclo límite de Van der Pol con μ = 1, en el plano de fases y en el tiempo."""

from typing import Final

from figures.calc_func import title
from figures.em_fields import Grid
from figures.ode_model_ref import VDP_MU, van_der_pol
from figures.ode_phase import orbit
from figures.ode_plot import direction_field, equilibrium, rk4, trajectory
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

MU: Final = VDP_MU[0]
PHASE: Final = Plot(70, 60, 540, 300, (-3.0, 3.0), (-3.5, 3.5))
TIME: Final = Plot(70, 470, 540, 150, (0.0, 40.0), (-3.0, 3.0))
FIELD: Final = Grid(-2.7, 2.7, -3.15, 3.15, 13, 8)
STEP: Final = 0.01
SETTLE_STEPS: Final = 3000          # 30 s: la trayectoria ya está en el ciclo
CYCLE_STEPS: Final = 680            # algo más de un periodo de 6,66
TIME_STEPS: Final = 4000
INNER: Final = (0.1, 0.0)
OUTER: Final = (3.0, 0.0)
CYCLE_WIDTH: Final = 3.0
INNER_STEPS: Final = 1000
OUTER_STEPS: Final = 500


def _cycle() -> list[tuple[float, float]]:
    f = van_der_pol(MU)
    settled = orbit(f, INNER, STEP, SETTLE_STEPS)[-1]
    return orbit(f, settled, STEP, CYCLE_STEPS)


def draw() -> str:
    c = Canvas(660, 680)
    f = van_der_pol(MU)
    title(c, 20, 18, "Plano de fases")
    PHASE.frame(c, ticks((-3, -2, -1, 0, 1, 2, 3)), ticks((-3, -2, -1, 0, 1, 2, 3)), "x", "v")
    direction_field(c, PHASE, lambda x, y: f(0.0, (x, y)), FIELD)
    trajectory(c, PHASE, orbit(f, INNER, STEP, INNER_STEPS), arrow_at=0.12)
    trajectory(c, PHASE, orbit(f, OUTER, STEP, OUTER_STEPS), arrow_at=0.05)
    trajectory(c, PHASE, _cycle(), color=YEL, width=CYCLE_WIDTH)
    equilibrium(c, PHASE, (0.0, 0.0), stable=False)
    title(c, 20, 425, "x(t) desde (0,1, 0)")
    TIME.frame(c, ticks((0, 10, 20, 30, 40)), ticks((-2, 0, 2)), "t", "x")
    points = rk4(f, 0.0, INNER, STEP, TIME_STEPS)
    TIME.curve(c, [(t, y[0]) for t, y in points], color=BLUE)
    return c.render()
