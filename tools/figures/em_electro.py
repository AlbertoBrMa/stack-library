"""Líneas de campo de cargas para las figuras de electrostática (capítulos 5 a 8).

Sobre `em_fields`: reparte el arranque de las líneas alrededor de una carga, las para al salir
de la gráfica o al llegar a otra carga, y las dibuja con su flecha.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from figures.em_fields import Vec, VectorField, draw_line, field_line
from figures.plot_axes import Plot
from figures.style import INK
from figures.svg import Canvas

type Stop = Callable[[float, float], bool]

MINUS: Final = "\N{MINUS SIGN}"                 # para rótulos: el guion es más corto
SIGMA: Final = "\N{GREEK SMALL LETTER SIGMA}"


@dataclass(frozen=True)
class Seeds:
    """`count` líneas que arrancan a `radius` del punto (x, y), giradas `phase` radianes."""

    x: float
    y: float
    radius: float
    count: int
    phase: float = 0.0

    def starts(self) -> list[Vec]:
        turn = 2 * math.pi / self.count
        return [(self.x + self.radius * math.cos(self.phase + k * turn),
                 self.y + self.radius * math.sin(self.phase + k * turn))
                for k in range(self.count)]


@dataclass(frozen=True)
class Tracing:
    """Paso (en unidades del problema; negativo para ir contra el campo) y número de pasos."""

    step: float
    steps: int
    arrow_at: float | None = 0.5
    color: str = INK


def outside(plot: Plot) -> Stop:
    """Cierto fuera del rectángulo de la gráfica."""
    (x0, x1), (y0, y1) = plot.x_range, plot.y_range
    return lambda x, y: not (min(x0, x1) <= x <= max(x0, x1) and min(y0, y1) <= y <= max(y0, y1))


def near(points: Sequence[Vec], radius: float) -> Stop:
    """Cierto a menos de `radius` de alguno de los puntos (las cargas donde acaba una línea)."""
    return lambda x, y: any(math.hypot(x - px, y - py) < radius for px, py in points)


def either(*stops: Stop) -> Stop:
    return lambda x, y: any(stop(x, y) for stop in stops)


def seeded_lines(field: VectorField, seeds: Seeds, tracing: Tracing, stop: Stop) -> list[list[Vec]]:
    return [field_line(field, start, step=tracing.step, steps=tracing.steps, stop=stop)
            for start in seeds.starts()]


def draw_seeded(
    c: Canvas, plot: Plot, field: VectorField, seeds: Seeds, tracing: Tracing, stop: Stop,
    keep: Callable[[list[Vec]], bool] | None = None,
) -> None:
    """Traza y dibuja las líneas de campo que arrancan alrededor de una carga.

    Las trazadas contra el campo (paso negativo) se invierten para que la flecha siga al campo;
    `keep` descarta las que no interesan (por ejemplo, las que ya se dibujaron desde otra carga).
    """
    for line in seeded_lines(field, seeds, tracing, stop):
        if keep is not None and not keep(line):
            continue
        ordered = line[::-1] if tracing.step < 0 else line
        draw_line(c, plot, ordered, color=tracing.color, arrow_at=tracing.arrow_at)


__all__ = [
    "MINUS", "SIGMA", "Seeds", "Stop", "Tracing", "draw_seeded", "either", "near", "outside",
    "seeded_lines",
]
