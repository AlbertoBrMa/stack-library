"""Capítulo 19: el cambio entre iteraciones de PageRank con tres factores de amortiguación."""

from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.la_eig_markov_model import pagerank_changes
from figures.la_logplot import decade_ticks, log_series, rate_line
from figures.la_matrix import entry
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 320.0
STEPS: Final = 150
FLOOR: Final = -12
ANCHOR: Final = 10              # iteración en la que arranca cada recta αᵏ
DOT_EVERY: Final = 5           # un punto de cada cinco, para que se vea la recta debajo
FLOOR_VALUE: Final = float(f"1e{FLOOR}")   # `10.0 ** FLOOR` pasaría por la libm
PLOT: Final = Plot(60.0, 30.0, 470.0, 240.0, (0.0, STEPS), (FLOOR, 0.5))
LEGEND_AT: Final = (170.0, 192.0)
SERIES: Final = ((0.5, INK), (0.85, BLUE), (0.95, YEL))


def _rate_end(change: float, alpha: float) -> float:
    """Última iteración de la recta αᵏ que sale de `change` en ANCHOR sin cruzar el suelo."""
    k, value = float(ANCHOR), change
    while k < STEPS and value * alpha >= FLOOR_VALUE:
        k, value = k + 1, value * alpha
    return k


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, ticks(range(0, STEPS + 1, 25)), decade_ticks(range(FLOOR, 1, 2)),
               "iteración k", "cambio ‖xₖ \N{MINUS SIGN} xₖ₋₁‖₁")
    rows = []
    for alpha, color in SERIES:
        changes = pagerank_changes(alpha, STEPS + 1)
        rate_line(PLOT, c, changes[ANCHOR], alpha, (ANCHOR, _rate_end(changes[ANCHOR], alpha)))
        points = [p for p in log_series(changes, FLOOR) if int(p[0]) % DOT_EVERY == 0]
        dots(PLOT, c, points, color=color)
        rows.append((f"\N{GREEK SMALL LETTER ALPHA} = {entry(alpha)}", color))
    legend(c, *LEGEND_AT, rows, backdrop=True)
    return c.render()
