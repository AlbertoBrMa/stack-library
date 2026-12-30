"""Capítulo 12: la log-verosimilitud relativa de la exponencial con 20 y 200 datos."""

from functools import partial
from typing import Final

from figures.calc_common import clipped
from figures.calc_labels import legend
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_stat_ci_model import Z95
from figures.prob_stat_model import exp_relative_loglik
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 270, (0.5, 1.7), (-6.0, 0.0))
SIZES: Final = ((20, BLUE), (200, YEL))
CUT: Final = -Z95 * Z95 / 2     # el borde del intervalo del 95 % del capítulo 13


def _parabola(n: int, ratio: float) -> float:
    return -n * (ratio - 1) ** 2 / 2


def draw() -> str:
    c = Canvas(640, 360)
    AX.frame(c, ticks((0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7), digits=1),
             ticks((-6, -5, -4, -3, -2, -1, 0)), "tasa dividida por su estimación",
             "log-verosimilitud relativa al máximo")
    lo, hi = AX.x_range
    c.line([AX.px(lo, CUT), AX.px(hi, CUT)], color=MUTE, width=THIN)
    AX.label(c, 1.0, CUT, decimal(CUT, 2), MUTE)
    for n, color in SIZES:
        clipped(AX, c, partial(exp_relative_loglik, n), lo, hi, color=color)
        clipped(AX, c, partial(_parabola, n), lo, hi, color=color, dashed=True, width=THIN)
    legend(c, AX.x(0.53), AX.y(-4.7), [("n = 20", BLUE), ("n = 200", YEL)], backdrop=True)
    AX.note(c, 1.36, -5.25, "discontinuas: parábolas", color=MUTE)
    AX.note(c, 1.36, -5.65, "de curvatura n", color=MUTE)
    return c.render()
