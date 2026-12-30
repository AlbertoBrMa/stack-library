"""Gráficas con ejes sobre un `svg.Canvas`: escalas lineales o logarítmicas, rejilla y curvas.

`Plot` es el rectángulo de la gráfica en píxeles y el rango de datos que representa; sus métodos
dibujan en el lienzo que se les pasa. `decimal`, `ticks` y `decades` preparan los rótulos de las
marcas con coma decimal y signo menos tipográfico. `spaced` y `sample` reparten un intervalo en
tramos iguales (las abscisas de una curva y sus puntos).
"""

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from figures.style import INK, MUTE, SMALL_SIZE, STROKE, THIN
from figures.svg import Canvas, Point, TextStyle

TICK = 5
DB_FLOOR = -200.0   # dB: lo que vale un cero exacto, muy por debajo de cualquier eje
DB_FLOOR_MAGNITUDE = 10 ** (DB_FLOOR / 20)
AXIS_TEXT = TextStyle(size=SMALL_SIZE, color=MUTE)

type Tick = tuple[float, str]


class SampleError(ValueError):
    def __init__(self, a: float, b: float, steps: int) -> None:
        super().__init__(f"para muestrear hacen falta a < b y un tramo o más, no {a}, {b}, {steps}")


class LogScaleError(ValueError):
    def __init__(self, span: tuple[float, float]) -> None:
        super().__init__(f"un eje logarítmico necesita valores positivos, no {span}")


def decimal(value: float, digits: int | None = None) -> str:
    """Número con coma decimal y signo menos tipográfico; sin `digits`, en formato corto (`g`)."""
    text = f"{value:g}" if digits is None else f"{value:.{digits}f}"
    return text.replace(".", ",").replace("-", "\N{MINUS SIGN}")


def ticks(values: Iterable[float], digits: int | None = None, unit: str = "") -> list[Tick]:
    """Marcas en los valores dados, rotuladas con `decimal` y la unidad, si la hay."""
    return [(value, f"{decimal(value, digits)} {unit}".strip()) for value in values]


def decades(lo: float, hi: float, unit: str = "") -> list[Tick]:
    """Marcas en cada potencia de diez entre lo y hi."""
    first, last = math.ceil(math.log10(lo) - 1e-9), math.floor(math.log10(hi) + 1e-9)
    return ticks([10.0**exp for exp in range(first, last + 1)], unit=unit)


def spaced(a: float, b: float, steps: int) -> list[float]:
    """`steps + 1` valores igualmente espaciados de a a b, los dos incluidos."""
    if steps < 1 or not a < b:
        raise SampleError(a, b, steps)
    return [a + (b - a) * k / steps for k in range(steps + 1)]


def sample(
    f: Callable[[float], float], a: float, b: float, steps: int,
) -> list[tuple[float, float]]:
    """Puntos (x, f(x)) en `steps` tramos iguales de a a b."""
    return [(x, f(x)) for x in spaced(a, b, steps)]


def logspace(start: float, stop: float, count: int) -> list[float]:
    """`count` valores en escala logarítmica de `start` a `stop`, los dos incluidos."""
    if count == 1:
        return [start]
    a, b = math.log10(start), math.log10(stop)
    return [10 ** (a + (b - a) * k / (count - 1)) for k in range(count)]


def db(value: complex) -> float:
    """Módulo en decibelios, con el suelo `DB_FLOOR` para los ceros exactos."""
    return 20 * math.log10(max(abs(value), DB_FLOOR_MAGNITUDE))


def _fraction(value: float, span: tuple[float, float], log: bool) -> float:
    lo, hi = span
    if log:
        return (math.log10(value) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
    return (value - lo) / (hi - lo)


@dataclass(frozen=True)
class Plot:
    """Rectángulo de una gráfica: (left, top) es la esquina de arriba a la izquierda, en píxeles."""

    left: float
    top: float
    width: float
    height: float
    x_range: tuple[float, float]
    y_range: tuple[float, float]
    x_log: bool = False
    y_log: bool = False

    def __post_init__(self) -> None:
        for log, span in ((self.x_log, self.x_range), (self.y_log, self.y_range)):
            if log and min(span) <= 0:
                raise LogScaleError(span)

    @property
    def bottom(self) -> float:
        return self.top + self.height

    @property
    def right(self) -> float:
        return self.left + self.width

    def x(self, value: float) -> float:
        return self.left + _fraction(value, self.x_range, self.x_log) * self.width

    def y(self, value: float) -> float:
        return self.top + (1 - _fraction(value, self.y_range, self.y_log)) * self.height

    def px(self, x: float, y: float) -> Point:
        return self.x(x), self.y(y)

    def frame(
        self,
        c: Canvas,
        x_ticks: Sequence[Tick],
        y_ticks: Sequence[Tick],
        x_label: str,
        y_label: str,
        *,
        x_grid: bool = False,
        tick_gap: float = 16,
        y_label_at: Point = (0, -16),
    ) -> None:
        """Rejilla horizontal discontinua (y vertical con `x_grid`), marcas, rótulos y nombres.

        `tick_gap` separa los números del eje x de su borde (el nombre va `tick_gap + 20` más
        abajo) y `y_label_at` coloca el nombre del eje y respecto a la esquina de arriba.
        """
        for value, text in y_ticks:
            y = self.y(value)
            c.line([(self.left, y), (self.right, y)], color=MUTE, width=THIN, dashed=True)
            c.text(self.left - 8, y, text, TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))
        for value, text in x_ticks:
            x = self.x(value)
            if x_grid:
                c.line([(x, self.top), (x, self.bottom)], color=MUTE, width=THIN, dashed=True)
            c.line([(x, self.bottom), (x, self.bottom + TICK)], color=MUTE, width=THIN)
            c.text(x, self.bottom + tick_gap, text, AXIS_TEXT)
        corner = [(self.left, self.top), (self.left, self.bottom), (self.right, self.bottom)]
        c.line(corner, color=INK, width=THIN)
        c.text(self.left + self.width / 2, self.bottom + tick_gap + 20, x_label, AXIS_TEXT)
        start = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
        c.text(self.left + y_label_at[0], self.top + y_label_at[1], y_label, start)

    def curve(
        self,
        c: Canvas,
        points: Sequence[tuple[float, float]],
        *,
        color: str = INK,
        dashed: bool = False,
        width: float = STROKE,
    ) -> None:
        """Curva que une los puntos (x, y) en unidades de los datos, recortada al rango vertical."""
        lo, hi = self.y_range
        c.line([self.px(x, min(max(y, lo), hi)) for x, y in points],
               color=color, dashed=dashed, width=width)

    def function(
        self,
        c: Canvas,
        f: Callable[[float], float],
        xs: Sequence[float] | None = None,
        *,
        steps: int = 400,
        color: str = INK,
        dashed: bool = False,
    ) -> None:
        """Curva y = f(x) en los puntos `xs` o, sin ellos, en `steps` tramos iguales del eje x."""
        if xs is None:
            xs = spaced(*self.x_range, steps)
        self.curve(c, [(x, f(x)) for x in xs], color=color, dashed=dashed)

    def stems(self, c: Canvas, points: Sequence[tuple[float, float]], *, color: str = INK) -> None:
        """Líneas verticales desde el suelo de la gráfica hasta cada valor: un espectro."""
        floor = self.y_range[0]
        for x, y in points:
            if y > floor:
                c.line([self.px(x, floor), self.px(x, y)], color=color)
                c.circle(*self.px(x, y), 2.5, fill=color)

    def label(self, c: Canvas, x: float, y: float, text: str, color: str = INK) -> None:
        """Rótulo de una curva que empieza en el punto (x, y), con un fondo que tapa la rejilla."""
        px, py = self.px(x, y)
        width = len(text) * SMALL_SIZE * 0.58 + 6
        c.backdrop(px + 2, py - 9, width, 18, radius=3)
        c.text(px + 5, py, text, TextStyle(anchor="start", size=SMALL_SIZE, color=color))

    def note(
        self, c: Canvas, x: float, y: float, text: str, *, color: str = INK, anchor: str = "start"
    ) -> None:
        """Texto anclado en el punto (x, y), sin fondo."""
        px, py = self.px(x, y)
        c.text(px, py, text, TextStyle(anchor=anchor, size=SMALL_SIZE, color=color))


__all__ = [
    "LogScaleError", "Plot", "SampleError", "Tick", "db", "decades", "decimal", "logspace",
    "sample", "spaced", "ticks",
]
