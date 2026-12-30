"""Capítulo 17: el algoritmo QR sobre la G del puente, sin desplazamiento y con él."""

from typing import Final

from figures.calc_labels import legend
from figures.la_eig_qr_model import off_diagonal, qr_off_diagonal, qr_slow_ratio
from figures.la_logplot import decade_ticks, rate_line, series_line
from figures.la_sys_model import bridge_conductances
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 320.0
STEPS: Final = 60
SHIFTED_STEPS: Final = 6
FLOOR: Final = -10
PLOT: Final = Plot(60.0, 30.0, 470.0, 240.0, (0.0, STEPS), (FLOOR, 0.5))
LEGEND_AT: Final = (180.0, 225.0)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, STEPS + 1, 10)), decade_ticks(range(FLOOR, 1, 2)),
               "paso k", "mayor elemento fuera de la diagonal")
    g = bridge_conductances()
    plain = [off_diagonal(g, shift=False), *qr_off_diagonal(g, STEPS, shift=False)]
    shifted = [off_diagonal(g, shift=True), *qr_off_diagonal(g, SHIFTED_STEPS, shift=True)]
    rate_line(PLOT, c, plain[1], qr_slow_ratio(), (1.0, float(STEPS)))
    series_line(PLOT, c, plain, FLOOR, color=BLUE)
    series_line(PLOT, c, shifted, FLOOR, color=YEL)
    legend(c, *LEGEND_AT, [("sin desplazamiento", BLUE), ("con desplazamiento (última fila)", YEL)],
           backdrop=True)
    return c.render()
