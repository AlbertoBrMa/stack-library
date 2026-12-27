"""Piezas de la parte de buscar y ordenar de *Estructuras de datos y algoritmos*.

- `Step` + `array_steps` dibujan una traza: varias filas de casillas, una debajo de otra, cada
  una con su rótulo a la izquierda (el paso), sus tonos, sus punteros y una nota a la derecha.
- `steps_height` dice cuánto ocupa una traza sin dibujarla.
- `span` marca un tramo de casillas con una llave plana y su rótulo debajo (un *run*, una
  mitad, un cubo).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from figures.dsa import CELL_H, CELL_W, array_row
from figures.style import INK, MUTE, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

# Lo que ocupan por encima de las casillas los punteros (flecha y nombre) o los índices solos.
POINTERS_ABOVE = 44
INDICES_ABOVE = 18
INDICES_BELOW = 18
ROW_GAP = 12
SPAN_TICK = 6
SPAN_TEXT_GAP = 12
# Ancho de la columna de rótulos y hueco entre las casillas y su rótulo o su nota.
STEP_LABEL_W = 90
STEP_TEXT_GAP = 10

LABEL_STYLE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
NOTE_STYLE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


@dataclass(frozen=True)
class Step:
    """Una fila de la traza: rótulo a la izquierda, casillas y nota a la derecha."""

    label: str
    values: Sequence[str]
    tones: Mapping[int, Tone] = field(default_factory=dict)
    pointers: Mapping[int, str] = field(default_factory=dict)
    note: str = ""
    indices: bool = False


def _above(step: Step) -> float:
    if step.pointers:
        return POINTERS_ABOVE
    return INDICES_ABOVE if step.indices else 0


def _below(step: Step) -> float:
    return INDICES_BELOW if step.indices and step.pointers else 0


def steps_height(steps: Sequence[Step], *, gap: float = ROW_GAP) -> float:
    """Alto total de la traza, desde lo más alto de la primera fila a lo más bajo de la última."""
    rows = sum(_above(s) + CELL_H + _below(s) for s in steps)
    return rows + gap * max(len(steps) - 1, 0)


def array_steps(
    canvas: Canvas, x: float, y: float, steps: Sequence[Step], *,
    label_w: float = STEP_LABEL_W, cell_w: float = CELL_W, gap: float = ROW_GAP,
) -> float:
    """Dibuja la traza con su esquina superior izquierda en (x, y); devuelve el alto ocupado.

    Las casillas empiezan en `x + label_w`; los rótulos acaban `STEP_TEXT_GAP` antes.
    """
    top = y
    for step in steps:
        row_y = top + _above(step)
        canvas.text(x + label_w - STEP_TEXT_GAP, row_y + CELL_H / 2, step.label, LABEL_STYLE)
        width = array_row(
            canvas, x + label_w, row_y, step.values, cell_w=cell_w, tones=step.tones,
            indices=step.indices, pointers=step.pointers,
        )
        if step.note:
            note_x = x + label_w + width + STEP_TEXT_GAP
            canvas.text(note_x, row_y + CELL_H / 2, step.note, NOTE_STYLE)
        top = row_y + CELL_H + _below(step) + gap
    return top - gap - y


def span(
    canvas: Canvas, x0: float, x1: float, y: float, label: str, *, color: str = INK,
) -> None:
    """Llave plana de x0 a x1 a la altura y (con las patas hacia arriba) y su rótulo debajo."""
    canvas.line([(x0, y - SPAN_TICK), (x0, y), (x1, y), (x1, y - SPAN_TICK)], color=color)
    style = TextStyle(size=SMALL_SIZE, color=color)
    canvas.text((x0 + x1) / 2, y + SPAN_TEXT_GAP, label, style)


__all__ = ["Step", "array_steps", "span", "steps_height"]
