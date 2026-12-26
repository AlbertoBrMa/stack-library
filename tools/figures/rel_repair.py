"""Figuras de la parte V de *Fiabilidad y reparación*: procedimientos en pasos y barras de rangos.

- `procedure`: una columna de pasos unidos por flechas, con notas a la derecha de cada paso y
  flechas de vuelta (a la izquierda) para los pasos que pueden mandar atrás («si falla la prueba,
  vuelve a las hipótesis»).
- `range_bars`: barras horizontales sobre un eje (lineal o logarítmico), una por fila, para
  comparar intervalos: tensiones que cubre cada norma, ESR de cada condensador frente a la
  ventana que pide un regulador, pérdidas de cada sustituto.
"""

import itertools
from collections.abc import Sequence
from dataclasses import dataclass

from figures import fit
from figures.blocks import LINE_GAP, BlockDiagram, Box
from figures.fit import PAD_X, TextTooWideError
from figures.plot_axes import Plot, Tick
from figures.style import BLUE, INK, MUTE, PLAIN, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

PAD_Y = 12
GAP_Y = 26          # espacio entre pasos: ahí va la flecha hacia abajo
LOOP_STEP = 22      # separación horizontal entre flechas de vuelta (y sus rótulos)
BAR_H = 16
VERTICAL = -90      # rótulos de las flechas de vuelta: se leen de abajo arriba


@dataclass(frozen=True)
class Step:
    """Un paso del procedimiento: título, líneas de detalle y una nota opcional a su derecha."""

    title: str
    lines: Sequence[str] = ()
    note: Sequence[str] = ()
    tone: Tone = PLAIN


@dataclass(frozen=True)
class Loop:
    """Flecha de vuelta del paso `source` al paso `target` (índices), con su rótulo."""

    source: int
    target: int
    label: str


def step_height(step: Step) -> float:
    return fit.box_height(len(step.lines), PAD_Y)


def procedure_height(steps: Sequence[Step], top: float = 10) -> float:
    return top + sum(step_height(s) for s in steps) + GAP_Y * (len(steps) - 1) + 10


def procedure(
    steps: Sequence[Step],
    loops: Sequence[Loop] = (),
    *,
    width: float = 680,
    box_x: float | None = None,
    box_w: float = 250,
) -> str:
    """Dibuja la columna de pasos; las notas van a la derecha y las vueltas a la izquierda."""
    margin = 30 + LOOP_STEP * len(loops)
    x = margin if box_x is None else box_x
    note_x = x + box_w + 18
    fit.check_fits([s.title for s in steps], box_w - 2 * PAD_X)
    fit.check_fits([line for s in steps for line in s.lines], box_w - 2 * PAD_X, SMALL_SIZE)
    fit.check_fits([line for s in steps for line in s.note], width - note_x - 6, SMALL_SIZE)
    d = BlockDiagram(width, procedure_height(steps))
    boxes: list[Box] = []
    y = 10.0
    for step in steps:
        h = step_height(step)
        boxes.append(d.box(x, y, box_w, h, step.title, step.lines, tone=step.tone))
        for k, line in enumerate(step.note):
            top = y + h / 2 - (len(step.note) - 1) * (SMALL_SIZE + LINE_GAP) / 2
            d.label(note_x, top + k * (SMALL_SIZE + LINE_GAP), line, anchor="start")
        y += h + GAP_Y
    for upper, lower in itertools.pairwise(boxes):
        d.arrow(upper.bottom(), lower.top())
    for k, loop in enumerate(loops):
        _loop(d, boxes[loop.source], boxes[loop.target], x - 14 - LOOP_STEP * k, loop.label)
    return d.svg()


def _loop(d: BlockDiagram, source: Box, target: Box, lane: float, label: str) -> None:
    start = source.left(0.5)
    end = target.left(0.5)
    d.arrow(start, (lane, start[1]), (lane, end[1]), end, color=BLUE)
    d.canvas.text(lane - 9, (start[1] + end[1]) / 2, label,
                  TextStyle(size=SMALL_SIZE, color=BLUE), rotate=VERTICAL)


@dataclass(frozen=True)
class Span:
    """Una fila de `range_bars`: rótulo a la izquierda e intervalo [lo, hi] sobre el eje."""

    label: str
    lo: float
    hi: float
    tone: Tone = PLAIN
    note: str = ""


def range_bars_height(rows: int, top: float = 34, gap: float = 30) -> float:
    return top + rows * gap + 52


def range_bars(
    spans: Sequence[Span],
    x_range: tuple[float, float],
    x_ticks: Sequence[Tick],
    x_label: str,
    *,
    x_log: bool = False,
    width: float = 680,
    label_w: float = 200,
    gap: float = 30,
    marks: Sequence[tuple[float, str]] = (),
) -> str:
    """Barras horizontales; `marks` son rectas verticales discontinuas con su rótulo arriba."""
    top = 34.0
    fit.check_fits([s.label for s in spans], label_w - 10, SMALL_SIZE)
    height = range_bars_height(len(spans), top, gap)
    c = Canvas(width, height)
    ax = Plot(label_w, top, width - label_w - 30, len(spans) * gap, x_range, (0, len(spans)),
              x_log=x_log)
    ax.frame(c, x_ticks, [], x_label, "", x_grid=True)
    for value, text in marks:
        px = ax.x(value)
        c.line([(px, top - 6), (px, ax.bottom)], color=INK, width=THIN, dashed=True)
        c.text(px, top - 16, text, TextStyle(size=SMALL_SIZE, color=INK))
    for k, span in enumerate(spans):
        y = top + gap * k + gap / 2
        c.text(label_w - 10, y, span.label, TextStyle(anchor="end", size=SMALL_SIZE))
        x0, x1 = ax.x(span.lo), ax.x(span.hi)
        c.rect(x0, y - BAR_H / 2, max(x1 - x0, 3), BAR_H, tone=span.tone, radius=3)
        if span.note:
            c.text(x1 + 6, y, span.note, TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()


__all__ = [
    "Loop",
    "Span",
    "Step",
    "TextTooWideError",
    "procedure",
    "procedure_height",
    "range_bars",
    "range_bars_height",
    "step_height",
]
