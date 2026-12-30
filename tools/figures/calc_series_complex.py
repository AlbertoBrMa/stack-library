"""El plano complejo de los capítulos 19 y 20 de *Cálculo*: ejes, circunferencias, flechas y puntos.

`ComplexPlane` es un cuadrado centrado en el origen con la misma escala en los dos ejes, para que
los ángulos y las circunferencias se vean sin deformar. Por dentro es un `plot_axes.Plot` de
-extent a extent: los ejes son los de `calc_func.origin_axes` y los puntos, los de `calc_common`.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import Final

from figures.calc_common import arc_points, dot_px
from figures.calc_func import AxisNames, origin_axes
from figures.plot_axes import Plot, ticks
from figures.style import INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, Point, TextStyle

CIRCLE_STEPS: Final = 180
ARC_STEPS: Final = 40
TICK_EPS: Final = 1e-9          # una marca justo en el borde cuenta como dentro
NAMES: Final = AxisNames("Re", "Im")


class PlaneSizeError(ValueError):
    def __init__(self, extent: float) -> None:
        super().__init__(f"el plano necesita un alcance positivo, no {extent}")


def _plot(cx: float, cy: float, scale: float, extent: float, back: float) -> Plot:
    """Gráfica de -back a extent en los dos ejes, con el origen en (cx, cy)."""
    side = (back + extent) * scale
    span = (-back, extent)
    return Plot(cx - back * scale, cy - extent * scale, side, side, span, span)


@dataclass(frozen=True)
class ComplexPlane:
    """Plano de -extent a extent en los dos ejes, centrado en (cx, cy) con `scale` px por unidad."""

    cx: float
    cy: float
    scale: float
    extent: float

    def __post_init__(self) -> None:
        if self.extent <= 0:
            raise PlaneSizeError(self.extent)

    @cached_property
    def plot(self) -> Plot:
        return _plot(self.cx, self.cy, self.scale, self.extent, self.extent)

    def px(self, z: complex) -> Point:
        return self.plot.px(z.real, z.imag)

    def axes(
        self, c: Canvas, tick_step: float | None = None, *, negative: float | None = None,
    ) -> None:
        """Ejes real e imaginario con punta, rótulos «Re» e «Im» y marcas cada `tick_step`.

        Con `negative`, los semiejes negativos solo llegan a esa distancia (en unidades), para las
        figuras que viven en el primer cuadrante.
        """
        back = self.extent if negative is None else negative
        marks = [] if tick_step is None else ticks(self._tick_values(tick_step, back))
        frame = _plot(self.cx, self.cy, self.scale, self.extent, back)
        origin_axes(frame, c, marks, marks, NAMES, color=MUTE)

    def _tick_values(self, step: float, back: float) -> list[float]:
        first = -math.floor(back / step + TICK_EPS)
        last = math.floor(self.extent / step + TICK_EPS)
        return [k * step for k in range(first, last + 1) if k != 0]

    def arc(self, c: Canvas, radius: float, start: float, stop: float, *,
            color: str = INK, dashed: bool = False, steps: int = ARC_STEPS) -> None:
        """Arco de circunferencia centrado en el origen, de `start` a `stop` radianes."""
        zs = [complex(x, y) for x, y in arc_points(radius, start, stop, steps)]
        c.line([self.px(z) for z in zs], color=color, width=THIN, dashed=dashed)

    def circle(self, c: Canvas, radius: float, *, color: str = MUTE, dashed: bool = True) -> None:
        self.arc(c, radius, 0.0, 2 * math.pi, color=color, dashed=dashed, steps=CIRCLE_STEPS)

    def vector(self, c: Canvas, z: complex, *, start: complex = 0j, color: str = INK) -> None:
        c.arrow([self.px(start), self.px(z)], color=color)

    def dot(self, c: Canvas, z: complex, *, color: str = INK, hollow: bool = False) -> None:
        dot_px(c, self.px(z), color=color, hollow=hollow)

    def path(self, c: Canvas, zs: Sequence[complex], *, color: str = INK,
             dashed: bool = False) -> None:
        c.line([self.px(z) for z in zs], color=color, dashed=dashed)

    def label(self, c: Canvas, z: complex, text: str, *, color: str = INK,
              anchor: str = "start", offset: Point = (6, -10)) -> None:
        x, y = self.px(z)
        c.text(x + offset[0], y + offset[1], text,
               TextStyle(size=SMALL_SIZE, color=color, anchor=anchor))


__all__ = ["ComplexPlane", "PlaneSizeError"]
