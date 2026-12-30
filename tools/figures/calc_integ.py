"""Figuras de las integrales de *Cálculo* (capítulos 10 a 13).

- `pieces` dibuja sobre un `Plot` los trozos de una suma de Riemann (rectángulos por la izquierda,
  la derecha, el centro, el máximo o el mínimo de cada trozo) o de una regla de integración
  numérica (trapecios y parábolas de Simpson).
- `extreme` busca el máximo o el mínimo de una función en un trozo, por muestreo.

El RC de referencia está en `calc_model_rc` y las áreas bajo una curva se rellenan con
`calc_common.shade_under`.
"""

from collections.abc import Callable
from typing import Final, Literal

from figures.plot_axes import Plot, spaced
from figures.style import BLUE, BLUE_BG
from figures.svg import Canvas, Point

type Func = Callable[[float], float]
type Rule = Literal["left", "right", "mid", "upper", "lower", "trap", "simpson"]

EXTREME_SAMPLES: Final = 64  # puntos por trozo al buscar su máximo o su mínimo
PARABOLA_STEPS: Final = 24   # tramos con los que se dibuja cada parábola de Simpson


class UnknownRuleError(ValueError):
    def __init__(self, rule: str) -> None:
        super().__init__(f"«{rule}» no es una regla de altura (left, right, mid, upper o lower)")


class OddPiecesError(ValueError):
    def __init__(self, n: int) -> None:
        super().__init__(f"Simpson necesita un número par de trozos, no {n}")


def extreme(f: Func, x0: float, x1: float, *, upper: bool) -> float:
    """Máximo (o mínimo) de f en [x0, x1], muestreado en `EXTREME_SAMPLES` + 1 puntos."""
    values = [f(x) for x in spaced(x0, x1, EXTREME_SAMPLES)]
    return max(values) if upper else min(values)


def height(f: Func, x0: float, x1: float, rule: Rule) -> float:
    """Altura del rectángulo de un trozo según la regla."""
    match rule:
        case "left":
            return f(x0)
        case "right":
            return f(x1)
        case "mid":
            return f((x0 + x1) / 2)
        case "upper" | "lower":
            return extreme(f, x0, x1, upper=rule == "upper")
        case _:
            raise UnknownRuleError(rule)


def _outline(f: Func, x0: float, x1: float, rule: Rule) -> list[tuple[float, float]]:
    """Contorno de la pieza en unidades de los datos, de (x0, 0) a (x1, 0) por arriba."""
    if rule == "trap":
        return [(x0, 0.0), (x0, f(x0)), (x1, f(x1)), (x1, 0.0)]
    if rule == "simpson":
        mid = (x0 + x1) / 2
        f0, fm, f1 = f(x0), f(mid), f(x1)
        half = (x1 - x0) / 2

        def parabola(x: float) -> float:
            s = (x - mid) / half
            return fm + (f1 - f0) / 2 * s + (f1 - 2 * fm + f0) / 2 * s * s

        xs = spaced(x0, x1, PARABOLA_STEPS)
        return [(x0, 0.0), *((x, parabola(x)) for x in xs), (x1, 0.0)]
    top = height(f, x0, x1, rule)
    return [(x0, 0.0), (x0, top), (x1, top), (x1, 0.0)]


def pieces(
    c: Canvas, ax: Plot, f: Func, a: float, b: float, n: int, rule: Rule, *,
    fill: str = BLUE_BG, stroke: str = BLUE,
) -> list[float]:
    """Dibuja los n trozos de [a, b] (n/2 parábolas con Simpson) y devuelve sus bordes."""
    if rule == "simpson" and n % 2:
        raise OddPiecesError(n)
    edges = spaced(a, b, n)
    step = 2 if rule == "simpson" else 1
    lo, hi = ax.y_range
    for k in range(0, n, step):
        outline = _outline(f, edges[k], edges[k + step], rule)
        corners: list[Point] = [ax.px(x, min(max(y, lo), hi)) for x, y in outline]
        c.polygon(corners, fill=fill, stroke=stroke)
    return edges


__all__ = [
    "Func", "OddPiecesError", "Rule", "UnknownRuleError", "extreme", "height", "pieces",
]
