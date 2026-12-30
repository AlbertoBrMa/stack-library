"""Capítulo 18: diagrama de bifurcación del mapa logístico x ← r·x·(1 - x), con r de 2,5 a 4.

Para cada columna de píxeles (un valor de r) se itera desde 0,2, se descartan 1000 valores y se
marcan los 120 siguientes; los valores que caen en píxeles contiguos se unen en un trazo vertical,
para que el SVG no lleve decenas de miles de puntos.
"""

from typing import Final

from figures.ode_num_chaos import logistic_tail
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas, num

PLOT: Final = Plot(70.0, 30.0, 480.0, 300.0, (2.5, 4.0), (0.0, 1.0))
COLUMNS: Final = 240
TRANSIENT: Final = 1000
KEEP: Final = 120
X0: Final = 0.2
MARKS: Final = ((3.0, "periodo 2"), (3.449, "4"), (3.5699, "caos"))


def column(r: float) -> str:
    """Trazos verticales (comandos de `path`) de los píxeles ocupados en la columna de r."""
    rows = sorted({round(PLOT.y(x)) for x in logistic_tail(r, X0, TRANSIENT, KEEP)})
    px, d, start = PLOT.x(r), [], rows[0]
    for prev, cur in zip(rows, [*rows[1:], None], strict=True):
        if cur is None or cur - prev > 1:
            d.append(f"M{num(px)} {start - 0.5}V{prev + 0.5}")
            start = cur if cur is not None else start
    return "".join(d)


def draw() -> str:
    c = Canvas(600, 400)
    PLOT.frame(c, ticks([2.5, 3.0, 3.5, 4.0]), ticks([0.0, 0.25, 0.5, 0.75, 1.0]),
               "parámetro r", "valores a los que vuelve x")
    step = (PLOT.x_range[1] - PLOT.x_range[0]) / COLUMNS
    paths = "".join(column(PLOT.x_range[0] + (k + 0.5) * step) for k in range(COLUMNS))
    c.path(paths, stroke=BLUE, width=PLOT.width / COLUMNS)
    for r, text in MARKS:
        c.line([PLOT.px(r, 0.0), PLOT.px(r, 0.08)], color=MUTE)
        PLOT.note(c, r, 0.03, f" {text}", color=MUTE)
    return c.render()
