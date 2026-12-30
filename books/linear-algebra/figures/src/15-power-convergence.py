"""Capítulo 15: el error del método de la potencia con cocientes 0,4 y 0,94."""

from typing import Final

from figures.calc_labels import legend
from figures.la_eig_model import (
    REFERENCE,
    REFERENCE_PAIRS,
    REFERENCE_START,
    ladder_eigenvalues,
    ladder_matrix,
    ladder_start,
    ladder_top_mode,
    matrix2,
    power_errors,
)
from figures.la_logplot import decade_ticks, rate_line, series_line
from figures.linalg import unit
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 320.0
STEPS: Final = 40
FLOOR: Final = -16
PLOT: Final = Plot(60.0, 30.0, 470.0, 240.0, (0.0, STEPS), (FLOOR, 0.5))
LEGEND_AT: Final = (320.0, 130.0)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, STEPS + 1, 5)), decade_ticks(range(FLOOR, 1, 2)),
               "iteración k", "error del autovector")
    (top, v), (second, _) = REFERENCE_PAIRS
    reference = power_errors(matrix2(REFERENCE), REFERENCE_START, unit(v), STEPS)
    eigen = ladder_eigenvalues()
    ladder = power_errors(ladder_matrix(), ladder_start(), ladder_top_mode(), STEPS)
    rate_line(PLOT, c, reference[1], second / top, (1.0, 38.0))
    rate_line(PLOT, c, ladder[5], eigen[-2] / eigen[-1], (5.0, STEPS))
    series_line(PLOT, c, reference, FLOOR, color=BLUE)
    series_line(PLOT, c, ladder, FLOOR, color=YEL)
    legend(c, *LEGEND_AT, [("A: |λ₂/λ₁| = 0,4", BLUE), ("cadena LC: |λ₂/λ₁| = 0,94", YEL)],
           backdrop=True)
    return c.render()
