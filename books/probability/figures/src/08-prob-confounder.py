"""Capítulo 8: la temperatura ambiente como causa común entre el ventilador y el componente."""

import statistics
from collections.abc import Sequence
from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.prob_limit_model import Cabinet, cabinet
from figures.prob_plot import rng, scatter
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

CABINETS: Final = 400
COOL_BELOW: Final = 20.0      # °C de ambiente: naves frescas
HOT_ABOVE: Final = 35.0       # °C de ambiente: naves calientes
RPM_RANGE: Final = (800.0, 3600.0)
TEMP_RANGE: Final = (50.0, 70.0)


def fit(ax: Plot, c: Canvas, group: Sequence[Cabinet], color: str) -> None:
    """Recta de mínimos cuadrados de la temperatura frente a la velocidad, en el tramo del grupo."""
    xs, ys = [g.rpm for g in group], [g.component for g in group]
    slope, intercept = statistics.linear_regression(xs, ys)
    ends = [min(xs), max(xs)]
    ax.curve(c, [(x, slope * x + intercept) for x in ends], color=color, width=2.5)


def draw() -> str:
    azar = rng()
    data = [cabinet(azar) for _ in range(CABINETS)]
    cool = [d for d in data if d.ambient < COOL_BELOW]
    hot = [d for d in data if d.ambient > HOT_ABOVE]
    middle = [d for d in data if COOL_BELOW <= d.ambient <= HOT_ABOVE]
    c = Canvas(640, 380)
    ax = Plot(80, 30, 520, 270, RPM_RANGE, TEMP_RANGE)
    ax.frame(c, ticks([1000, 1500, 2000, 2500, 3000, 3500]), ticks([50, 55, 60, 65, 70]),
             "velocidad del ventilador (rpm)", "temperatura del componente (°C)")
    for group, color in ((middle, MUTE), (cool, BLUE), (hot, YEL)):
        scatter(c, ax, [(d.rpm, d.component) for d in group], color=color, radius=2.0)
    fit(ax, c, data, INK)
    fit(ax, c, cool, BLUE)
    fit(ax, c, hot, YEL)
    legend(c, 100, 50, [
        ("todos los armarios", INK),
        ("naves frescas (< 20 °C)", BLUE),
        ("naves calientes (> 35 °C)", YEL),
    ], backdrop=True)
    return c.render()
