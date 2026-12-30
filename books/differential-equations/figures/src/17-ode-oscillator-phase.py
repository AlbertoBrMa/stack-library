"""Capítulo 17: el oscilador normalizado en el plano de fases con cuatro métodos y h·ω0 = 0,5.

Euler se sale del dibujo en espiral; RK4 (3000 pasos) se cierra despacio hacia el centro; el
Euler simpléctico recorre una elipse inclinada y Verlet otra casi encima de la circunferencia.
"""

import math
from typing import Final

from figures.calc_labels import legend
from figures.ode_num_symplectic import orbit, osc_euler, osc_rk4, osc_symplectic, osc_verlet
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

H: Final = 0.5
SPAN: Final = (-2.2, 2.2)
SIDE: Final = 360.0
PLOT: Final = Plot(70.0, 30.0, SIDE, SIDE, SPAN, SPAN)
EULER_STEPS: Final = 12
RK4_STEPS: Final = 3000
CLOSED_STEPS: Final = 200
CIRCLE_POINTS: Final = 180
START: Final = (0.0, 1.0)


def circle() -> list[tuple[float, float]]:
    return [(steady(math.cos(a)), steady(math.sin(a)))
            for a in spaced(0.0, 2 * math.pi, CIRCLE_POINTS)]


def draw() -> str:
    c = Canvas(560, 450)
    axis = ticks([-2.0, -1.0, 0.0, 1.0, 2.0])
    PLOT.frame(c, axis, axis, "corriente normalizada", "tensión normalizada", x_grid=True)
    PLOT.curve(c, circle(), color=MUTE, dashed=True)
    PLOT.curve(c, orbit(osc_rk4, START, H, RK4_STEPS), color=MUTE, width=THIN)
    PLOT.curve(c, orbit(osc_symplectic, START, H, CLOSED_STEPS), color=BLUE)
    PLOT.curve(c, orbit(osc_verlet, START, H, CLOSED_STEPS), color=INK)
    euler = [p for p in orbit(osc_euler, START, H, EULER_STEPS)
             if max(abs(p[0]), abs(p[1])) <= SPAN[1]]
    PLOT.curve(c, euler, color=YEL)
    rows = [("Euler", YEL), ("RK4, 3000 pasos", MUTE), ("Euler simpléctico", BLUE),
            ("Verlet", INK)]
    legend(c, PLOT.left + 10, PLOT.top + 14, rows, backdrop=True)
    return c.render()
