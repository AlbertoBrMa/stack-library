"""Capítulo 15: los pasos de Dormand-Prince sobre la órbita de Kepler de excentricidad 0,9.

Arriba, la elipse con un punto en cada paso aceptado (tolerancia 1e-6); abajo, el paso h en
escala logarítmica frente al tiempo, con un aspa en cada paso rechazado.
"""

import math
from typing import Final

from figures.calc_common import dot
from figures.la_logplot import decade_ticks, exponent
from figures.ode_num_plot import cross, log_steps
from figures.ode_num_rk import (
    DORMAND_PRINCE,
    KEPLER_E,
    KEPLER_PERIOD,
    KEPLER_START,
    adaptive,
    kepler,
)
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

TOL: Final = 1e-6
SCALE: Final = 240.0                         # píxeles por unidad de longitud, en los dos ejes
X_SPAN: Final = (-2.0, 0.3)
Y_SPAN: Final = (-0.5, 0.5)
ORBIT: Final = Plot(60.0, 20.0, SCALE * 2.3, SCALE * 1.0, X_SPAN, Y_SPAN)
STEPS: Final = Plot(60.0, 330.0, SCALE * 2.3, 150.0, (0.0, KEPLER_PERIOD), (-3.0, 0.0))
ELLIPSE_POINTS: Final = 240
SEMI_MINOR: Final = math.sqrt(1 - KEPLER_E * KEPLER_E)


def ellipse() -> list[tuple[float, float]]:
    """La órbita exacta: x = cos E - e, y = b·sen E."""
    return [(steady(math.cos(a)) - KEPLER_E, SEMI_MINOR * steady(math.sin(a)))
            for a in spaced(0.0, 2 * math.pi, ELLIPSE_POINTS)]


def draw() -> str:
    c = Canvas(640, 530)
    run = adaptive(kepler, 0.0, KEPLER_START, KEPLER_PERIOD, DORMAND_PRINCE, TOL)
    ORBIT.frame(c, ticks([-2.0, -1.5, -1.0, -0.5, 0.0]), ticks([-0.5, 0.0, 0.5]), "x", "y")
    ORBIT.curve(c, ellipse(), color=MUTE)
    dot(ORBIT, c, 0.0, 0.0, color=INK, r=5.0)
    ORBIT.note(c, -0.04, -0.06, "centro", anchor="end")
    for _, y in run.points:
        dot(ORBIT, c, y[0], y[1], color=BLUE)
    ORBIT.note(c, 0.02, 0.4, "perihelio", color=MUTE)
    ORBIT.note(c, -1.84, 0.0, "afelio", color=MUTE)
    STEPS.frame(c, ticks([0, 1, 2, 3, 4, 5, 6]), decade_ticks(range(-3, 1)),
                "tiempo t (una vuelta: 2π)", "paso h")
    STEPS.curve(c, log_steps(run.steps()), color=BLUE)
    for t, h in run.rejected:
        cross(c, STEPS, t, exponent(h))
    STEPS.note(c, 1.0, -2.3, f"{len(run.points) - 1} pasos aceptados (puntos azules)",
               color=BLUE)
    STEPS.note(c, 1.0, -2.6, f"{len(run.rejected)} rechazados (aspas)", color=MUTE)
    return c.render()
