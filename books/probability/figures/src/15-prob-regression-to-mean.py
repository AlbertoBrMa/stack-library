"""Capítulo 15: offset de 10.000 chips en dos medidas, con la diagonal y la recta de regresión."""

from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import scatter
from figures.prob_stat_reg_model import REWORK_LIMIT, offsets, regression_slope
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

LIMIT: Final = 4.0
AX: Final = Plot(80, 30, 400, 400, (-LIMIT, LIMIT), (-LIMIT, LIMIT))
STRIP_OPACITY: Final = 0.15
DOT: Final = 1.0
SHOWN: Final = 2500           # de los 10.000 chips: con todos, el SVG pasa de 1 MB


def _strips(c: Canvas) -> None:
    for a, b in ((-LIMIT, -REWORK_LIMIT), (REWORK_LIMIT, LIMIT)):
        c.polygon([AX.px(a, -LIMIT), AX.px(b, -LIMIT), AX.px(b, LIMIT), AX.px(a, LIMIT)],
                  fill=YEL, opacity=STRIP_OPACITY)


def draw() -> str:
    c = Canvas(560, 500)
    _strips(c)
    marks = ticks((-4, -2, 0, 2, 4), unit=" mV")
    AX.frame(c, marks, marks, "offset en la primera medida", "offset en la segunda medida",
             x_grid=True)
    first, second = offsets()
    pairs = list(zip(first, second, strict=True))[:SHOWN]
    scatter(c, AX, [p for p in pairs if abs(p[0]) <= REWORK_LIMIT], color=BLUE, radius=DOT)
    scatter(c, AX, [p for p in pairs if abs(p[0]) > REWORK_LIMIT], color=YEL, radius=DOT)
    AX.curve(c, [(-LIMIT, -LIMIT), (LIMIT, LIMIT)], color=MUTE, dashed=True, width=1.8)
    slope = regression_slope()
    AX.curve(c, [(-LIMIT, -slope * LIMIT), (LIMIT, slope * LIMIT)], color=BLUE, width=2.2)
    legend(c, AX.x(-3.85), AX.y(3.7),
           [("diagonal: segunda = primera", MUTE),
            (f"regresión: pendiente {decimal(slope, 1)}", BLUE),
            (f"chips apartados, |primera| > {REWORK_LIMIT:g} mV", YEL)], backdrop=True)
    return c.render()
