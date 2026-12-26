"""Figuras de la parte II de *Fiabilidad y reparación*: histogramas y árboles de fallos.

`bin_counts` reparte valores en clases iguales y `histogram` las dibuja con `rel_stats.bars`
sobre un `Plot` (los ejes los pone `Plot.frame`). `gate` dibuja una puerta AND u OR de árbol de
fallos con la convención habitual (la AND con base plana, la OR con base curva) y `event` y
`basic_event` los sucesos: rectángulo para los intermedios y círculo para los básicos, con su
probabilidad debajo.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from figures.plot_axes import Plot
from figures.rel_stats import bars
from figures.style import ACCENT, BG, FONT_SIZE, INK, MUTE, PLAIN, SMALL_SIZE, STROKE, Tone
from figures.svg import Canvas, Point, TextStyle, num

type GateKind = Literal["and", "or"]

GATE_W = 36
GATE_H = 30
BASIC_R = 24
PROBABILITY_CHAR_W = 7.2   # ancho por carácter del fondo de la probabilidad (holgado a 12 px)


class BinsError(ValueError):
    def __init__(self, lo: float, hi: float, bins: int) -> None:
        super().__init__(f"clases imposibles: de {lo} a {hi} en {bins}")


def bin_counts(values: Sequence[float], lo: float, hi: float, bins: int) -> list[int]:
    """Valores en cada una de `bins` clases iguales entre lo y hi (los de fuera se ignoran)."""
    if bins < 1 or hi <= lo:
        raise BinsError(lo, hi, bins)
    width = (hi - lo) / bins
    counts = [0] * bins
    for value in values:
        if lo <= value <= hi:
            counts[min(int((value - lo) / width), bins - 1)] += 1
    return counts


def histogram(
    ax: Plot, c: Canvas, counts: Sequence[int], lo: float, hi: float,
    *, tone: Tone = ACCENT, gap: float = 1.0,
) -> None:
    """Barras de un histograma de clases iguales entre lo y hi, en las unidades del eje y."""
    width = (hi - lo) / len(counts)
    edges = [lo + k * width for k in range(len(counts) + 1)]
    bars(c, ax, edges, counts, tone=tone, gap=gap)


@dataclass(frozen=True)
class Gate:
    """Puerta ya dibujada: `inputs` es el punto de la base y `output`, el de la punta."""

    center: Point
    kind: GateKind

    @property
    def output(self) -> Point:
        return (self.center[0], self.center[1] - GATE_H / 2)

    @property
    def inputs(self) -> Point:
        return (self.center[0], self.center[1] + GATE_H / 2)


def gate(c: Canvas, center: Point, kind: GateKind, *, tone: Tone = PLAIN) -> Gate:
    """Puerta de árbol de fallos con la salida hacia arriba."""
    x, y = center
    left, right = x - GATE_W / 2, x + GATE_W / 2
    top, bottom = y - GATE_H / 2, y + GATE_H / 2
    if kind == "and":
        d = (f"M {num(left)} {num(bottom)} L {num(left)} {num(y)}"
             f" A {num(GATE_W / 2)} {num(GATE_H / 2)} 0 0 1 {num(right)} {num(y)}"
             f" L {num(right)} {num(bottom)} Z")
    else:
        d = (f"M {num(left)} {num(bottom)}"
             f" Q {num(left)} {num(top + 6)} {num(x)} {num(top)}"
             f" Q {num(right)} {num(top + 6)} {num(right)} {num(bottom)}"
             f" Q {num(x)} {num(bottom - 9)} {num(left)} {num(bottom)} Z")
    c.path(d, fill=tone.fill, stroke=tone.stroke)
    c.text(x, y + 5, "Y" if kind == "and" else "O",
           TextStyle(size=SMALL_SIZE, weight="700", color=tone.stroke))
    return Gate(center, kind)


def _probability(c: Canvas, x: float, y: float, p: str) -> None:
    if p:
        w = len(p) * PROBABILITY_CHAR_W
        c.backdrop(x - w / 2 - 3, y - 8, w + 6, 16, radius=3)
        c.text(x, y, p, TextStyle(size=SMALL_SIZE, color=MUTE, mono=True))


def event(
    c: Canvas, center: Point, width: float, lines: Sequence[str], p: str = "",
    *, tone: Tone = PLAIN,
) -> tuple[Point, Point]:
    """Suceso intermedio (rectángulo); devuelve los puntos de arriba y de abajo para unir líneas."""
    x, y = center
    h = 12 + len(lines) * (FONT_SIZE + 3)
    c.rect(x - width / 2, y - h / 2, width, h, tone=tone)
    first = y - (len(lines) - 1) * (FONT_SIZE + 3) / 2
    for k, line in enumerate(lines):
        c.text(x, first + k * (FONT_SIZE + 3), line, TextStyle(color=tone.text))
    _probability(c, x, y + h / 2 + 11, p)
    return (x, y - h / 2), (x, y + h / 2 + (20 if p else 0))


def basic_event(c: Canvas, center: Point, lines: Sequence[str], p: str = "") -> Point:
    """Suceso básico (círculo) con el texto debajo y la probabilidad al final; devuelve su cima."""
    x, y = center
    c.circle(x, y, BASIC_R, fill=BG, stroke=INK)
    c.text(x, y, p, TextStyle(size=SMALL_SIZE, mono=True))
    for k, line in enumerate(lines):
        c.text(x, y + BASIC_R + 12 + k * (SMALL_SIZE + 3), line, TextStyle(size=SMALL_SIZE))
    return (x, y - BASIC_R)


def connect(c: Canvas, upper: Point, lower: Point) -> None:
    """Línea en escuadra de una entrada de puerta (arriba) a un suceso (abajo)."""
    mid = (upper[1] + lower[1]) / 2
    c.line([upper, (upper[0], mid), (lower[0], mid), lower], color=INK, width=STROKE)


__all__ = [
    "BASIC_R", "GATE_H", "GATE_W", "BinsError", "Gate", "basic_event", "bin_counts", "connect",
    "event", "gate", "histogram",
]
