"""Colas, búferes circulares y pilas."""

import math
from collections.abc import Mapping, Sequence

from figures.style import ACCENT, BLUE, FONT_SIZE, MUTE, PAD, PLAIN, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle, arrow_head, num

OUTER = 86
INNER = 50
CELL = 38
POINTER = 36
INDEX_GAP = 10
LABEL_GAP = 8
RING_MARGIN = 64
# Alto de la banda del array (título, índices, casillas y punteros) y su margen superior.
ARRAY_BAND = 118
ARRAY_TOP = 12
# Por debajo de este seno, una etiqueta de puntero va centrada (arriba o abajo del anillo).
SIDEWAYS = 0.1
INDEX_STYLE = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True)


def polar(centre: Point, radius: float, angle: float) -> Point:
    """Punto a `radius` del centro; ángulo en grados, 0 arriba y en el sentido del reloj."""
    rad = math.radians(angle - 90)
    return (centre[0] + radius * math.cos(rad), centre[1] + radius * math.sin(rad))


def sector(centre: Point, start: float, end: float) -> str:
    a, b = polar(centre, OUTER, start), polar(centre, OUTER, end)
    c, d = polar(centre, INNER, end), polar(centre, INNER, start)
    return (
        f"M{num(a[0])} {num(a[1])} A{OUTER} {OUTER} 0 0 1 {num(b[0])} {num(b[1])}"
        f" L{num(c[0])} {num(c[1])} A{INNER} {INNER} 0 0 0 {num(d[0])} {num(d[1])} Z"
    )


def turn_arrow(canvas: Canvas, centre: Point, radius: float) -> None:
    """Flecha curva en el centro del anillo: el sentido en que avanzan los índices."""
    start, end = polar(centre, radius, -50), polar(centre, radius, 50)
    canvas.path(
        f"M{num(start[0])} {num(start[1])} A{radius} {radius} 0 0 1 {num(end[0])} {num(end[1])}",
        stroke=MUTE,
    )
    before = polar(centre, radius, 40)
    canvas.polygon(arrow_head(end, before), fill=MUTE)
    canvas.text(centre[0], centre[1] + 4, "avanza", TextStyle(size=SMALL_SIZE - 1, color=MUTE))


def pointer(canvas: Canvas, centre: Point, angle: float, label: str) -> None:
    tail, tip = polar(centre, OUTER + POINTER, angle), polar(centre, OUTER + 3, angle)
    canvas.arrow([tail, tip], color=BLUE)
    text_at = polar(centre, OUTER + POINTER + LABEL_GAP, angle)
    side = math.sin(math.radians(angle))
    anchor = "start" if side > SIDEWAYS else "end" if side < -SIDEWAYS else "middle"
    vertical = 0 if anchor != "middle" else (-LABEL_GAP if text_at[1] < centre[1] else LABEL_GAP)
    style = TextStyle(anchor=anchor, color=BLUE, weight="600")
    canvas.text(text_at[0], text_at[1] + vertical, label, style)


def draw_ring(
    canvas: Canvas, centre: Point, size: int, items: Mapping[int, str],
    pointers: Mapping[int, str],
) -> None:
    step = 360 / size
    for index in range(size):
        tone = ACCENT if index in items else PLAIN
        shape = sector(centre, index * step, (index + 1) * step)
        canvas.path(shape, fill=tone.fill, stroke=tone.stroke)
        mid = (index + 0.5) * step
        if index in items:
            at = polar(centre, (OUTER + INNER) / 2, mid)
            canvas.text(at[0], at[1], items[index], TextStyle(mono=True))
        at = polar(centre, INNER - INDEX_GAP, mid)
        canvas.text(at[0], at[1], str(index), INDEX_STYLE)
    turn_arrow(canvas, centre, INNER - 28)
    for index, label in pointers.items():
        pointer(canvas, centre, (index + 0.5) * step, label)


def draw_cells(
    canvas: Canvas, origin: Point, contents: Sequence[str], filled: Sequence[bool],
) -> None:
    """Fila de casillas con su índice encima."""
    x0, y0 = origin
    for index, text in enumerate(contents):
        x = x0 + index * CELL
        canvas.rect(x, y0, CELL, CELL, tone=ACCENT if filled[index] else PLAIN, radius=0)
        canvas.text(x + CELL / 2, y0 + CELL / 2, text, TextStyle(mono=True))
        canvas.text(x + CELL / 2, y0 - 10, str(index), INDEX_STYLE)


def cell_markers(canvas: Canvas, origin: Point, markers: Mapping[int, str]) -> None:
    """Flechas que suben hasta una casilla desde su etiqueta, debajo de la fila."""
    x0, y0 = origin
    for index, label in markers.items():
        x = x0 + index * CELL + CELL / 2
        canvas.arrow([(x, y0 + CELL + 30), (x, y0 + CELL + 3)], color=BLUE)
        canvas.text(x, y0 + CELL + 30 + LABEL_GAP + 2, label, TextStyle(color=BLUE, weight="600"))


def ring_buffer(
    size: int, items: Mapping[int, str], *, head: int, tail: int,
    head_label: str = "cabeza", tail_label: str = "cola",
    array_name: str = "", stacked: bool = False,
) -> str:
    """Búfer circular de `size` casillas; con `array_name`, también el array que lo guarda, a la
    derecha o, con `stacked`, debajo (más estrecho: cabe en un móvil sin scroll)."""
    pointers = {head: head_label, tail: tail_label}
    if head == tail:
        pointers = {head: f"{head_label} = {tail_label}"}
    ring_size = 2 * (OUTER + POINTER + RING_MARGIN)
    ring_height = 2 * (OUTER + POINTER + LABEL_GAP + PAD)
    array_width = size * CELL + 2 * PAD if array_name else 0
    array_height = ARRAY_BAND if array_name else 0
    origin: Point
    if stacked:
        canvas = Canvas(max(ring_size, array_width), ring_height + array_height)
        origin = ((canvas.width - size * CELL) / 2, ring_height + ARRAY_TOP)
    else:
        canvas = Canvas(ring_size + array_width, ring_height)
        origin = (ring_size + PAD, ring_height / 2 - CELL / 2 - 10)
    centre = (canvas.width / 2 if stacked else ring_size / 2, ring_height / 2)
    draw_ring(canvas, centre, size, items, pointers)
    if array_name:
        contents = [items.get(i, "") for i in range(size)]
        draw_cells(canvas, origin, contents, [i in items for i in range(size)])
        title_style = TextStyle(anchor="start", mono=True, color=MUTE, size=SMALL_SIZE)
        canvas.text(origin[0], origin[1] - 34, array_name, title_style)
        cell_markers(canvas, origin, pointers)
    return canvas.render()


def fifo(items: Sequence[str], *, in_label: str = "entra", out_label: str = "sale") -> str:
    """Cola: se mete por la derecha (el final) y se saca por la izquierda (el principio)."""
    margin = 90
    canvas = Canvas(2 * margin + len(items) * CELL, CELL + 60)
    origin = (margin, 30.0)
    draw_cells(canvas, origin, items, [True] * len(items))
    mid = origin[1] + CELL / 2
    right = margin + len(items) * CELL
    canvas.arrow([(right + margin - 20, mid), (right + 4, mid)], color=BLUE)
    canvas.arrow([(margin - 4, mid), (20, mid)], color=BLUE)
    label = TextStyle(color=BLUE, weight="600", size=SMALL_SIZE)
    canvas.text(right + margin / 2, mid - FONT_SIZE, in_label, label)
    canvas.text(margin / 2, mid - FONT_SIZE, out_label, label)
    return canvas.render()


def stack(items: Sequence[str], *, top_label: str = "cima") -> str:
    """Pila vertical: el último elemento de `items` es la cima, arriba."""
    width = 3 * CELL
    canvas = Canvas(width + 140, len(items) * CELL + 2 * PAD)
    for row, text in enumerate(reversed(items)):
        y = PAD + row * CELL
        canvas.rect(PAD, y, width, CELL, tone=ACCENT if row == 0 else PLAIN, radius=0)
        canvas.text(PAD + width / 2, y + CELL / 2, text, TextStyle(mono=True))
    mid = PAD + CELL / 2
    canvas.arrow([(PAD + width + 50, mid), (PAD + width + 4, mid)], color=BLUE)
    style = TextStyle(anchor="start", color=BLUE, weight="600")
    canvas.text(PAD + width + 58, mid, top_label, style)
    return canvas.render()
