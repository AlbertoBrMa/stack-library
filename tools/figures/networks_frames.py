"""Tramas y paquetes como una fila de casillas (cabeceras, datos, cola) con su tamaño, y llaves
debajo que agrupan varias casillas («paquete IP: hasta 1500 B»).

A diferencia de `bitfields`, el ancho de cada casilla no es proporcional a sus bits: una carga de
1500 bytes al lado de una cabecera de 14 no se podría leer.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from figures.style import FONT_SIZE, MUTE, PLAIN, SMALL_SIZE, Tone, text_width
from figures.svg import Canvas, TextStyle

MARGIN = 10
TITLE_ROW = 28
LINE_GAP = 4
SPAN_ROW = 38
TICK = 6
BRACKET_DROP = 10
CELL_PAD = 10


@dataclass(frozen=True)
class Cell:
    """Una casilla: su nombre, su tamaño («14 B») y líneas de detalle más pequeñas."""

    name: str
    width: float
    size: str = ""
    detail: Sequence[str] = ()
    tone: Tone = PLAIN
    mono: bool = False


@dataclass(frozen=True)
class Span:
    """Llave bajo las casillas `first` a `last` (ambas incluidas); `level` la baja una fila más."""

    first: int
    last: int
    label: str
    level: int = 0


def cell_height(cells: Sequence[Cell]) -> float:
    lines = max(len(c.detail) + (1 if c.size else 0) for c in cells)
    return 2 * CELL_PAD + FONT_SIZE + lines * (SMALL_SIZE + LINE_GAP)


def check(cells: Sequence[Cell], spans: Sequence[Span]) -> None:
    for span in spans:
        if not 0 <= span.first <= span.last < len(cells):
            msg = f"la llave «{span.label}» va de {span.first} a {span.last}: no hay esas casillas"
            raise ValueError(msg)
    for item in cells:
        longest = max([text_width(item.name, mono=item.mono)]
                      + [text_width(d, SMALL_SIZE) for d in item.detail]
                      + [text_width(item.size, SMALL_SIZE, mono=True)])
        if longest > item.width - 6:
            msg = f"el texto de la casilla «{item.name}» no cabe en {item.width} px"
            raise ValueError(msg)


def frame(cells: Sequence[Cell], spans: Sequence[Span] = (), *, title: str = "") -> str:
    check(cells, spans)
    top = MARGIN + (TITLE_ROW if title else 0)
    height = cell_height(cells)
    levels = max((s.level + 1 for s in spans), default=0)
    edges: list[float] = [MARGIN]
    for item in cells:
        edges.append(edges[-1] + item.width)
    canvas = Canvas(edges[-1] + MARGIN, top + height + levels * SPAN_ROW + MARGIN)
    if title:
        canvas.text(MARGIN, MARGIN + TITLE_ROW / 2 - 2, title,
                    TextStyle(anchor="start", mono=True, weight="600"))
    for item, x in zip(cells, edges, strict=False):
        draw_cell(canvas, item, x, top, height)
    for span in spans:
        y = top + height + BRACKET_DROP + span.level * SPAN_ROW
        draw_span(canvas, edges[span.first] + 2, edges[span.last + 1] - 2, y, span.label)
    return canvas.render()


def draw_cell(canvas: Canvas, item: Cell, x: float, y: float, height: float) -> None:
    canvas.rect(x, y, item.width, height, tone=item.tone, radius=0)
    lines = ([item.size] if item.size else []) + list(item.detail)
    total = FONT_SIZE + len(lines) * (SMALL_SIZE + LINE_GAP)
    cursor = y + (height - total) / 2 + FONT_SIZE / 2
    centre = x + item.width / 2
    canvas.text(centre, cursor, item.name,
                TextStyle(weight="600", mono=item.mono, color=item.tone.text))
    cursor += FONT_SIZE / 2 + LINE_GAP
    for i, line in enumerate(lines):
        is_size = i == 0 and bool(item.size)
        style = TextStyle(size=SMALL_SIZE, color=item.tone.text if is_size else MUTE,
                          mono=is_size)
        canvas.text(centre, cursor + SMALL_SIZE / 2, line, style)
        cursor += SMALL_SIZE + LINE_GAP


def draw_span(canvas: Canvas, x1: float, x2: float, y: float, label: str) -> None:
    canvas.line([(x1, y), (x1, y + TICK), (x2, y + TICK), (x2, y)], color=MUTE)
    canvas.text((x1 + x2) / 2, y + TICK + 12, label, TextStyle(size=SMALL_SIZE, color=MUTE))
