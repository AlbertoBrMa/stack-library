"""Capítulo 2: identificadores aleatorios que caben antes de una colisión, según sus bits."""

import math
from typing import Final

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 360.0
BITS: Final = (16, 128)
Y_EXP: Final = (0, 20)
PLOT: Final = Plot(60.0, 30.0, 510.0, 270.0, BITS, Y_EXP)
LEVELS: Final = ((0.5, "P = 0,5", BLUE), (1e-6, "P = 10\u207b\u2076", INK),
                 (1e-12, "P = 10\u207b\u00b9\u00b2", YEL))
MARKS: Final = ((28, "Git, 7 cifras", 1, "start"), (122, "UUID v4", -1, "end"))
LEGEND_AT: Final = (450.0, 215.0)


def capacity(bits: int, p: float) -> float:
    """Identificadores con los que la colisión llega a p: raíz de 2·2^b·(-ln(1 - p))."""
    return math.sqrt(2.0 * 2.0**bits * -math.log1p(-p))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(16, 129, 16)), decade_ticks(range(0, 21, 4)),
               "bits aleatorios del identificador", "identificadores generados")
    for bits, text, side, anchor in MARKS:
        PLOT.curve(c, [(bits, Y_EXP[0]), (bits, Y_EXP[1])], color=MUTE, width=1.0)
        PLOT.note(c, bits + side, Y_EXP[1] - 1, text, color=MUTE, anchor=anchor)
    rows = []
    for p, text, color in LEVELS:
        points = [(b, exponent(capacity(b, p))) for b in range(BITS[0], BITS[1] + 1, 2)]
        PLOT.curve(c, [(x, y) for x, y in points if y >= Y_EXP[0]], color=color)
        rows.append((text, color))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
