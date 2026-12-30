"""Capítulo 19: Van der Pol con μ = 1000 resuelto con el BDF de paso variable del proyecto.

Arriba, x(t) de 0 a 3000 con un punto en cada paso aceptado; abajo, el paso h en escala
logarítmica (en el exponente, `la_logplot`): decenas de unidades en los tramos lentos y
milésimas en los saltos.
"""

from typing import Final

from figures.calc_common import dots
from figures.la_logplot import decade_ticks, exponent
from figures.ode_num_bdf import bdf, van_der_pol
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, THIN
from figures.svg import Canvas

T_END: Final = 3000.0
TOL: Final = 1e-6
TOP: Final = Plot(70.0, 30.0, 480.0, 170.0, (0.0, T_END), (-2.5, 2.5))
LOW: Final = Plot(70.0, 260.0, 480.0, 170.0, (0.0, T_END), (-6.0, 2.0))


def draw() -> str:
    c = Canvas(600, 490)
    run = bdf(van_der_pol, (0.0, T_END), [2.0, 0.0], rtol=TOL, atol=TOL)
    time_ticks = ticks([0.0, 500.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0])
    TOP.frame(c, time_ticks, ticks([-2.0, -1.0, 0.0, 1.0, 2.0]), "tiempo t", "x")
    TOP.curve(c, [(t, y[0]) for t, y in zip(run.ts, run.ys, strict=True)], color=INK, width=THIN)
    dots(TOP, c, [(t, y[0]) for t, y in zip(run.ts, run.ys, strict=True)][::25], color=BLUE)
    LOW.frame(c, time_ticks, decade_ticks(range(-6, 3)), "tiempo t", "paso h")
    steps = [(b, exponent(b - a)) for a, b in zip(run.ts, run.ts[1:], strict=False)]
    LOW.curve(c, steps, color=BLUE)
    return c.render()
