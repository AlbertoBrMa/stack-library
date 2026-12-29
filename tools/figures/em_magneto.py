"""Piezas de dibujo de la magnetostática de *Electromagnetismo y ondas* (capítulos 12 a 15).

Cortes de bobinados y ejes en coordenadas del problema, sobre un `Plot`, y la siembra de líneas
de campo que se cierran (las de B, que no empiezan ni acaban). Los campos salen de
`em_model_magneto`; aquí solo se dibuja.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from figures.em_fields import Vec, VectorField, current_mark, draw_line, field_line
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE, THIN, YEL_BG, Tone
from figures.svg import Canvas

WINDING_TONE: Final = Tone(YEL_BG, MUTE)
CLOSE_FRACTION: Final = 0.6     # una línea se da por cerrada al volver a esta fracción del paso
MIN_CLOSE_STEPS: Final = 10     # pasos antes de mirar si la línea ha vuelto al principio


@dataclass(frozen=True)
class Section:
    """Corte rectangular de un bobinado: centro (x, y) y tamaño en coordenadas del problema."""

    x: float
    y: float
    width: float
    height: float
    into: bool


def winding(c: Canvas, plot: Plot, section: Section) -> None:
    """Rectángulo del bobinado con la marca de la corriente (cruz si entra, punto si sale)."""
    left, top = plot.px(section.x - section.width / 2, section.y + section.height / 2)
    right, bottom = plot.px(section.x + section.width / 2, section.y - section.height / 2)
    c.rect(left, top, right - left, bottom - top, tone=WINDING_TONE, radius=1, width=THIN)
    current_mark(c, *plot.px(section.x, section.y), section.into)


def axis(c: Canvas, plot: Plot, start: Vec, end: Vec) -> None:
    """Eje de simetría: línea discontinua y fina entre dos puntos del problema."""
    c.line([plot.px(*start), plot.px(*end)], color=MUTE, width=THIN, dashed=True)


def inside(plot: Plot) -> Callable[[float, float], bool]:
    """Condición de parada de `field_line`: la línea ha salido del rango de la gráfica."""
    (x0, x1), (y0, y1) = plot.x_range, plot.y_range

    def outside(x: float, y: float) -> bool:
        return not (x0 <= x <= x1 and y0 <= y <= y1)

    return outside


def closed_line(field: VectorField, start: Vec, *, step: float, steps: int,
                stop: Callable[[float, float], bool]) -> list[Vec]:
    """Línea de campo que se corta al volver a su punto de partida o al salir de la figura."""
    line = field_line(field, start, step=step, steps=steps, stop=stop)
    for k in range(MIN_CLOSE_STEPS, len(line)):
        if math.dist(line[k], start) < CLOSE_FRACTION * abs(step):
            return [*line[: k + 1], start]
    return line


def full_line(field: VectorField, start: Vec, *, step: float, steps: int,
              stop: Callable[[float, float], bool]) -> list[Vec]:
    """Línea entera por una semilla: cerrada si vuelve, o hacia atrás y hacia delante si sale."""
    ahead = closed_line(field, start, step=step, steps=steps, stop=stop)
    if ahead[-1] == start and len(ahead) > MIN_CLOSE_STEPS:
        return ahead
    behind = field_line(field, start, step=-step, steps=steps, stop=stop)
    return [*reversed(behind[1:]), *ahead]


def draw_lines(c: Canvas, plot: Plot, field: VectorField, seeds: Sequence[Vec], *,
               step: float, steps: int, color: str = BLUE, arrow_at: float = 0.25) -> None:
    """Dibuja la línea de campo entera de cada semilla, con su punta de flecha."""
    stop = inside(plot)
    for seed in seeds:
        line = full_line(field, seed, step=step, steps=steps, stop=stop)
        draw_line(c, plot, line, color=color, arrow_at=arrow_at)


__all__ = [
    "WINDING_TONE", "Section", "axis", "closed_line", "draw_lines", "full_line", "inside",
    "winding",
]
