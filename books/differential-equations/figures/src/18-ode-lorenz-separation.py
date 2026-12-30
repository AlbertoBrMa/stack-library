"""Capítulo 18: dos trayectorias de Lorenz que empiezan a 1e-9 la una de la otra.

Arriba, x(t) de las dos (RK4, h = 0,01, de t = 0 a 40); abajo, su distancia en escala
logarítmica (en el exponente, `la_logplot`) con la recta de pendiente λ = 0,906 discontinua.
"""

import math
from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_model_ref import LORENZ_START
from figures.ode_num_chaos import LORENZ_H, LORENZ_LYAPUNOV, lorenz_run, separations
from figures.ode_plot import steady
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

STEPS: Final = 4000
DELTA: Final = 1e-9
T_END: Final = STEPS * LORENZ_H
TOP: Final = Plot(70.0, 30.0, 480.0, 170.0, (0.0, T_END), (-20.0, 20.0))
LOW: Final = Plot(70.0, 260.0, 480.0, 190.0, (0.0, T_END), (-10.0, 2.0))
ANCHOR_T: Final = 20.0
EVERY: Final = 10
THIN_OUT: Final = 2
DECADE_PER_UNIT: Final = steady(LORENZ_LYAPUNOV / math.log(10))


def draw() -> str:
    c = Canvas(600, 510)
    time_ticks = ticks([0.0, 10.0, 20.0, 30.0, 40.0])
    TOP.frame(c, time_ticks, ticks([-20.0, -10.0, 0.0, 10.0, 20.0]), "tiempo t", "x")
    a = lorenz_run(LORENZ_START, LORENZ_H, STEPS)
    b = lorenz_run((LORENZ_START[0] + DELTA, *LORENZ_START[1:]), LORENZ_H, STEPS)
    times = [k * LORENZ_H for k in range(STEPS + 1)]
    TOP.curve(c, [(times[k], b[k][0]) for k in range(0, STEPS + 1, THIN_OUT)], color=YEL)
    TOP.curve(c, [(times[k], a[k][0]) for k in range(0, STEPS + 1, THIN_OUT)], color=BLUE,
              width=THIN)
    legend(c, TOP.left + 44, TOP.top + 12,
           [("desde (1, 1, 1)", BLUE), ("desde (1 + 10⁻⁹, 1, 1)", YEL)], backdrop=True)
    LOW.frame(c, time_ticks, decade_ticks(range(-10, 3, 2)), "tiempo t", "distancia entre las dos")
    gaps = separations(a, b)
    LOW.curve(c, [(times[k], exponent(gaps[k])) for k in range(1, STEPS + 1, EVERY)], color=INK)
    k0 = round(ANCHOR_T / LORENZ_H)
    y0 = exponent(gaps[k0])
    LOW.curve(c, [(t, y0 + DECADE_PER_UNIT * (t - ANCHOR_T)) for t in (12.0, 34.0)],
              color=MUTE, dashed=True)
    LOW.note(c, 27.0, -7.0, "pendiente λ = 0,906", color=MUTE)
    return c.render()
