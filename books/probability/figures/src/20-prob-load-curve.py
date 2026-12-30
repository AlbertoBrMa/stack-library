"""Capítulo 20: el tiempo medio en el sistema de la M/M/1 frente a la ocupación."""

from typing import Final

from figures.calc_common import dots
from figures.calc_labels import grouped
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.prob_est_queue_model import (
    LOAD_CUSTOMERS,
    LOAD_RUNS,
    MEAN_SERVICE,
    load_runs,
    sojourn_theory,
)
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

MS: Final = 1000.0
TOP_MS: Final = 400.0
AX: Final = Plot(70, 30, 560, 300, (0.0, 1.0), (0.0, TOP_MS))
CURVE_END: Final = 0.975
THEORY: Final = (f"teoría: {decimal(MEAN_SERVICE * MS)} ms / "
                 "(1 \N{MINUS SIGN} \N{GREEK SMALL LETTER RHO})")


def draw() -> str:
    c = Canvas(660, 400)
    AX.frame(c, ticks((0, 0.2, 0.4, 0.6, 0.8, 1), digits=1), ticks((0, 100, 200, 300, 400)),
             "ocupación \N{GREEK SMALL LETTER RHO}", "tiempo medio en el sistema W (ms)")
    c.line([AX.px(1.0, 0.0), AX.px(1.0, TOP_MS)], color=MUTE, width=THIN, dashed=True)
    AX.curve(c, [(r, sojourn_theory(r) * MS) for r in spaced(0.0, CURVE_END, 300)], color=BLUE)
    for rho, means in load_runs():
        dots(AX, c, [(rho, m * MS) for m in means], color=YEL)
    AX.label(c, 0.05, 330.0, THEORY, color=BLUE)
    AX.label(c, 0.05, 290.0, f"{LOAD_RUNS} simulaciones de {grouped(LOAD_CUSTOMERS)} peticiones",
             color=YEL)
    return c.render()
