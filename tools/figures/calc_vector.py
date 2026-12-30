"""Piezas de las figuras de la segunda mitad de la parte V de *Cálculo* (capítulos 24 a 26).

Flechas circulares (circulaciones, sentidos de recorrido), curvas paramétricas y polilíneas con
sus puntos, dibujadas a través de un `Plot` de `plot_axes`. Los puntos y los arcos son los de
`calc_common`.
"""

import math
from collections.abc import Callable, Sequence
from typing import Final

from figures.calc_common import arc_points, dot
from figures.plot_axes import Plot, spaced
from figures.style import INK, STROKE
from figures.svg import Canvas

ARC_STEPS: Final = 48          # tramos de la polilínea de un arco completo
MIN_ARC_STEPS: Final = 2
CURVE_STEPS: Final = 200       # tramos de una curva paramétrica
FULL_TURN: Final = 360.0

type Param = Callable[[float], tuple[float, float]]


def loop_arrow(
    c: Canvas, cx: float, cy: float, r: float, *,
    start: float = 0.0, sweep: float = 300.0, color: str = INK, width: float = STROKE,
) -> None:
    """Arco con punta al final, en píxeles, con ángulos en grados matemáticos: un sentido de giro
    (antihorario si `sweep` es positivo)."""
    steps = max(MIN_ARC_STEPS, math.ceil(ARC_STEPS * abs(sweep) / FULL_TURN))
    arc = arc_points(r, math.radians(start), math.radians(start + sweep), steps)
    c.arrow([(cx + x, cy - y) for x, y in arc], color=color, width=width)


def param_curve(
    c: Canvas, plot: Plot, curve: Param, t0: float, t1: float, *,
    color: str = INK, dashed: bool = False, width: float = STROKE,
) -> None:
    """Curva paramétrica (x(t), y(t)) para t de t0 a t1, sin recortar."""
    pts = [curve(t) for t in spaced(t0, t1, CURVE_STEPS)]
    c.line([plot.px(x, y) for x, y in pts], color=color, dashed=dashed, width=width)


def polyline(
    c: Canvas, plot: Plot, points: Sequence[tuple[float, float]], *,
    color: str = INK, dots: bool = False, dashed: bool = False,
) -> None:
    """Polilínea por los puntos dados (en unidades de la gráfica), con un punto en cada uno."""
    c.line([plot.px(x, y) for x, y in points], color=color, dashed=dashed)
    if dots:
        for x, y in points:
            dot(plot, c, x, y, color=color)


__all__ = ["Param", "loop_arrow", "param_curve", "polyline"]
