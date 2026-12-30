"""Capítulo 18: el reparto entre sana, degradada y averiada semana a semana."""

from typing import Final

from figures.calc_labels import legend
from figures.la_eig_markov_model import REPAIR, evolve, reliability_chain, stationary
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 320.0
WEEKS: Final = 104
PLOT: Final = Plot(60.0, 24.0, 470.0, 240.0, (0.0, WEEKS), (0.0, 1.0))
LEGEND_AT: Final = (330.0, 110.0)
NEW: Final = (1.0, 0.0, 0.0)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, WEEKS + 1, 13)), ticks((0, 0.5, 1), 1),
               "semana", "probabilidad")
    for level in stationary(reliability_chain(REPAIR)):
        c.line([PLOT.px(0.0, level), PLOT.px(WEEKS, level)], color=MUTE, width=THIN, dashed=True)
    repaired = evolve(reliability_chain(REPAIR), NEW, WEEKS)
    plain = evolve(reliability_chain(), NEW, WEEKS)
    for state, color in enumerate((BLUE, YEL, INK)):
        PLOT.curve(c, [(k, p[state]) for k, p in enumerate(repaired)], color=color)
    PLOT.curve(c, [(k, p[2]) for k, p in enumerate(plain)], color=INK, dashed=True)
    legend(c, *LEGEND_AT, [("sana", BLUE), ("degradada", YEL), ("averiada", INK),
                           ("averiada sin reparación (a trazos)", INK)], backdrop=True)
    return c.render()
