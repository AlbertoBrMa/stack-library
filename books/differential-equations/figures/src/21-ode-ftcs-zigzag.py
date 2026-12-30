"""Capítulo 21: FTCS con 19 nodos tras unos 20 s, con r = 0,5 (estable) y r = 0,51 (zigzag)."""

from functools import partial
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.ode_pde_model import ALPHA, LENGTH, cooling_series
from figures.ode_pde_numeric import ftcs, spacing
from figures.ode_pde_plot import MM, profile
from figures.ode_plot import steady
from figures.plot_axes import Plot, ticks
from figures.style import INK, MUTE, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
PLOT: Final = Plot(56.0, 28.0, 470.0, 240.0, (0.0, LENGTH / MM), (-10.0, 55.0))
NODES: Final = 19
SIMULATED_S: Final = 20.0
RUNS: Final = ((0.5, INK), (0.51, YEL))
LEGEND_AT: Final = (300.0, 36.0)


def _run(r: float) -> tuple[float, list[tuple[float, float]]]:
    """Instante simulado y nodos (x en mm, u) con extremos incluidos."""
    dx = spacing(NODES)
    steps = round(SIMULATED_S * ALPHA / (r * dx**2))
    u = [0.0, *ftcs(NODES, r, steps), 0.0]
    t = steps * r * dx**2 / ALPHA
    return t, [(steady(i * dx / MM), steady(v)) for i, v in enumerate(u)]


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, 101, 20)), ticks(range(-10, 51, 10)), "x (mm)",
               "temperatura sobre los bloques (K)")
    t_stable, _ = _run(RUNS[0][0])
    PLOT.curve(c, profile(partial(cooling_series, t=t_stable)), color=MUTE)
    for r, color in RUNS:
        _, nodes = _run(r)
        dots(PLOT, c, nodes, color=color, joined=True)
    rows = [("serie del capítulo 20", MUTE)]
    rows += [(f"FTCS, r = {r:g}".replace(".", ","), color) for r, color in RUNS]
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
