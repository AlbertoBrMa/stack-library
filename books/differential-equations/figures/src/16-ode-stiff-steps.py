"""Capítulo 16: el paso de Dormand-Prince en el circuito con dos constantes de tiempo.

El paso (escala logarítmica) frente al tiempo, con la línea del límite de estabilidad de
Dormand-Prince, 3,307/|λ rápido|, y el paso fijo de 50 ms con el que Euler implícito y el trapecio
resuelven el mismo circuito.
"""

from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.ode_num_plot import log_steps
from figures.ode_num_rk import DORMAND_PRINCE, adaptive
from figures.ode_num_stiff import (
    filter_fast_eigenvalue,
    filter_rhs,
    r_tableau,
    real_boundary,
    thin_out,
)
from figures.plot_axes import Plot, decimal
from figures.style import BLUE, INK, THIN, YEL
from figures.svg import Canvas

TOL: Final = 1e-6
FIRST_STEP: Final = 1e-6
T_END: Final = 5.0
IMPLICIT_STEP: Final = 0.05
EVERY: Final = 40
DETAIL_UNTIL: Final = 0.05          # s: hasta aquí se dibujan todos los pasos
PLOT: Final = Plot(70.0, 30.0, 500.0, 280.0, (-6.0, exponent(T_END)), (-6.0, -1.0))


def draw() -> str:
    c = Canvas(620, 380)
    PLOT.frame(c, decade_ticks(range(-6, 1)), decade_ticks(range(-6, 0)),
               "tiempo t al final del paso (s)", "paso h (s)")
    run = adaptive(filter_rhs, 0.0, (0.0, 0.0), T_END, DORMAND_PRINCE, TOL, FIRST_STEP)
    ends = [(t + h, h) for t, h in run.steps()[:-1]]
    early = [p for p in ends if p[0] < DETAIL_UNTIL]
    shown = early + thin_out(ends[len(early):], EVERY)
    PLOT.curve(c, [(exponent(t), y) for t, y in log_steps(shown)], color=BLUE)
    limit = real_boundary(r_tableau(DORMAND_PRINCE)) / filter_fast_eigenvalue()
    left, right = PLOT.x_range
    c.line([PLOT.px(left, exponent(limit)), PLOT.px(right, exponent(limit))], color=INK,
           width=THIN, dashed=True)
    c.line([PLOT.px(left, exponent(IMPLICIT_STEP)), PLOT.px(right, exponent(IMPLICIT_STEP))],
           color=YEL)
    legend(c, PLOT.left + 30, PLOT.top + 30, [
        (f"Dormand-Prince: {len(run.points) - 1} pasos", BLUE),
        (f"límite de estabilidad: {decimal(limit * 1e6, 0)} \N{MICRO SIGN}s", INK),
        ("Euler implícito y trapecio: 50 ms, 100 pasos", YEL),
    ], backdrop=True)
    return c.render()
