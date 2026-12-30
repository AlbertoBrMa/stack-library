"""Capítulo 1: proporción de placas defectuosas entre las n primeras, con tres semillas."""

from typing import Final

from figures.calc_common import decade_points
from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.plot_axes import Plot, ticks
from figures.prob_plot import SEED, rng
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 340.0
P_DEFECTIVE: Final = 0.02
LO_EXP: Final = 1
HI_EXP: Final = 5
PER_DECADE: Final = 40
Y_MAX: Final = 0.14
PLOT: Final = Plot(60.0, 30.0, 510.0, 250.0, (LO_EXP, HI_EXP), (0.0, Y_MAX))
COLORS: Final = (BLUE, INK, YEL)
LEGEND_AT: Final = (420.0, 50.0)


def running_proportion(seed: int, marks: list[int]) -> list[tuple[float, float]]:
    """(log10 n, proporción de defectuosas entre las n primeras) en cada n de `marks`."""
    gen = rng(seed)
    wanted, points, defective = set(marks), [], 0
    for n in range(1, marks[-1] + 1):
        defective += gen.random() < P_DEFECTIVE
        if n in wanted:
            points.append((exponent(n), defective / n))
    return points


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    marks = sorted({round(n) for n in decade_points(LO_EXP, HI_EXP, PER_DECADE)})
    PLOT.frame(c, decade_ticks(range(LO_EXP, HI_EXP + 1)),
               ticks((0.0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.12, 0.14), 2), "número de placas n",
               "proporción de defectuosas")
    PLOT.curve(c, [(LO_EXP, P_DEFECTIVE), (HI_EXP, P_DEFECTIVE)], color=MUTE, dashed=True)
    rows = []
    for k, color in enumerate(COLORS):
        PLOT.curve(c, running_proportion(SEED + k, marks), color=color)
        rows.append((f"semilla {SEED + k}", color))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
