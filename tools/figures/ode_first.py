"""Piezas de dibujo de la Parte I de *Ecuaciones diferenciales*, sobre un `plot_axes.Plot`.

- `phase_line`: la línea de fases de y' = f(y) a una altura fija de la gráfica: la recta, los
  equilibrios (llenos si son estables, huecos si no, con `ode_plot.equilibrium`) y una flecha en
  cada tramo entre equilibrios, en el sentido del signo de f.
- `stability`: clasifica un equilibrio por el signo de f a sus dos lados.
"""

import itertools
from collections.abc import Callable, Sequence
from typing import Final

from figures.ode_plot import equilibrium
from figures.plot_axes import Plot
from figures.style import INK, STROKE
from figures.svg import Canvas

ARROW_PX: Final = 24.0
PROBE: Final = 1e-6


class NoEquilibriumError(ValueError):
    def __init__(self, value: float) -> None:
        super().__init__(f"{value} no es un equilibrio: f no se anula ni cambia de signo allí")


def stability(f: Callable[[float], float], point: float, probe: float = PROBE) -> bool:
    """True si las soluciones vuelven a `point` desde los dos lados (f > 0 a la izquierda y < 0
    a la derecha); False si no. `probe` es la distancia a la que se mira el signo."""
    left, right = f(point - probe), f(point + probe)
    if left == 0.0 and right == 0.0:
        raise NoEquilibriumError(point)
    return left > 0.0 > right


def _segments(span: tuple[float, float], points: Sequence[float]) -> list[tuple[float, float]]:
    edges = [span[0], *sorted(points), span[1]]
    return [(a, b) for a, b in itertools.pairwise(edges) if b > a]


def phase_line(
    c: Canvas,
    plot: Plot,
    f: Callable[[float], float],
    equilibria: Sequence[float],
    level: float,
    *,
    color: str = INK,
) -> None:
    """Línea de fases horizontal en la ordenada `level` de `plot`, para el rango x de `plot`."""
    span = (min(plot.x_range), max(plot.x_range))
    c.line([plot.px(span[0], level), plot.px(span[1], level)], color=color, width=STROKE)
    for a, b in _segments(span, equilibria):
        middle = (a + b) / 2
        x, y = plot.px(middle, level)
        sign = 1.0 if f(middle) > 0 else -1.0
        half = ARROW_PX / 2 * sign
        c.arrow([(x - half, y), (x + half, y)], color=color)
    for point in equilibria:
        equilibrium(c, plot, (point, level), stable=stability(f, point), color=color)


__all__ = ["NoEquilibriumError", "phase_line", "stability"]
