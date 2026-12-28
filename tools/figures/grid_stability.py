"""Piezas de las gráficas de estabilidad de *Sistemas eléctricos de potencia* (capítulos 20 a 24).

`shade_between` rellena el área entre dos curvas de una `Plot` (las áreas iguales), `marker` traza
una vertical rotulada en un valor del eje x y `traces` dibuja varias series temporales con su
rótulo, recortadas al rango vertical de la gráfica. El rayo de la falta de los unifilares está en
`grid_oneline` y el modelo de la red de nueve nudos, en `grid_model_nine`.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from figures.plot_axes import Plot
from figures.style import INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

SHADE_STEPS: Final = 120        # tramos con los que se aproxima el borde de un área sombreada
SAMPLE_STEPS: Final = 200
MARKER_LABEL_Y: Final = 4.0     # px desde el techo de la gráfica hasta el rótulo de una vertical
MARKER_TOP: Final = 14.0        # px desde el techo hasta donde empieza la vertical, bajo el rótulo


class EmptySpanError(ValueError):
    def __init__(self, x0: float, x1: float) -> None:
        super().__init__(f"el tramo sombreado necesita x0 < x1, no {x0} y {x1}")


@dataclass(frozen=True)
class Trace:
    """Serie temporal: puntos (x, y) en unidades de los datos, color, trazo y rótulo.

    El rótulo empieza en el punto `label_at` (unidades de los datos); sin él, no se rotula.
    """

    points: Sequence[tuple[float, float]]
    color: str = INK
    dashed: bool = False
    label: str = ""
    label_at: tuple[float, float] | None = None


def shade_between(
    c: Canvas,
    ax: Plot,
    upper: Callable[[float], float],
    lower: Callable[[float], float],
    x0: float,
    x1: float,
    *,
    fill: str,
) -> None:
    """Rellena el área entre `upper` y `lower` de x0 a x1 (unidades de los datos)."""
    if x1 <= x0:
        raise EmptySpanError(x0, x1)
    xs = [x0 + (x1 - x0) * k / SHADE_STEPS for k in range(SHADE_STEPS + 1)]
    top = [ax.px(x, upper(x)) for x in xs]
    bottom = [ax.px(x, lower(x)) for x in reversed(xs)]
    c.polygon(top + bottom, fill=fill)


def marker(c: Canvas, ax: Plot, x: float, text: str, *, color: str = MUTE) -> None:
    """Vertical discontinua en x, de abajo arriba de la gráfica, con el rótulo encima."""
    px = ax.x(x)
    c.line([(px, ax.top + MARKER_TOP), (px, ax.bottom)], color=color, width=THIN, dashed=True)
    c.text(px, ax.top + MARKER_LABEL_Y, text, TextStyle(size=SMALL_SIZE, color=color))


def traces(c: Canvas, ax: Plot, series: Sequence[Trace]) -> None:
    """Dibuja cada serie (recortada al rango vertical) y su rótulo, si lo tiene."""
    for s in series:
        ax.curve(c, s.points, color=s.color, dashed=s.dashed)
        if s.label and s.label_at is not None:
            ax.label(c, s.label_at[0], s.label_at[1], s.label, s.color)


def sample(
    f: Callable[[float], float], x0: float, x1: float, steps: int = SAMPLE_STEPS,
) -> list[tuple[float, float]]:
    """Puntos (x, f(x)) en `steps` tramos iguales de x0 a x1."""
    return [(x0 + (x1 - x0) * k / steps, f(x0 + (x1 - x0) * k / steps)) for k in range(steps + 1)]


__all__ = ["EmptySpanError", "Trace", "marker", "sample", "shade_between", "traces"]
