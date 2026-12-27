"""Piezas de la parte II de *Estructuras de datos y algoritmos*: listas enlazadas y tablas.

- `linked_list` dibuja nodos en fila, simples (`[valor | •]→`) o dobles (`[• | valor | •]⇄`),
  con un nodo centinela opcional que cierra la lista doble en un círculo.
- `chained_table` dibuja una tabla hash con encadenamiento: casillas en columna y, a la derecha
  de cada una, la cadena de sus claves.
"""

from collections.abc import Mapping, Sequence

from figures.dsa import DOT_R, HEADER_END_STYLE, label
from figures.style import BLUE, INK, MUTE, MUTED, PLAIN, SMALL_SIZE, Tone, text_width
from figures.svg import Canvas, TextStyle

NODE_H = 34
VALUE_W = 44
POINTER_W = 22
LINK_GAP = 34
WRAP_GAP = 14
SLOT_W = 40
SLOT_GAP = 8
SLOT_INDEX_GAP = 12
# Hueco entre la punta de la flecha final y el texto del terminador.
TERMINATOR_GAP = 6
TERMINATOR_TEXT_GAP = 2
NULL_INSET = 4


def node_width(*, doubly: bool = False, value_w: float = VALUE_W) -> float:
    return value_w + POINTER_W * (2 if doubly else 1)


def wrap_depth(*, sentinel: bool, doubly: bool) -> float:
    """Lo que sobresalen por arriba y por abajo las líneas que cierran el círculo."""
    return 2 * WRAP_GAP if sentinel and doubly else 0


def _dot(canvas: Canvas, x: float, y: float) -> None:
    canvas.circle(x, y, DOT_R, fill=INK)


def _null(canvas: Canvas, x: float, y: float, w: float, h: float) -> None:
    """Puntero nulo: una diagonal que tacha la casilla del puntero."""
    canvas.line([(x + NULL_INSET, y + h - NULL_INSET), (x + w - NULL_INSET, y + NULL_INSET)],
                color=MUTE)


def list_node(
    canvas: Canvas, x: float, y: float, value: str, *,
    doubly: bool = False, tone: Tone = PLAIN, value_w: float = VALUE_W, dashed: bool = False,
) -> float:
    """Un nodo con su esquina superior izquierda en (x, y); devuelve su ancho."""
    width = node_width(doubly=doubly, value_w=value_w)
    canvas.rect(x, y, width, NODE_H, tone=tone, radius=0, dashed=dashed)
    left = x + (POINTER_W if doubly else 0)
    if doubly:
        canvas.line([(left, y), (left, y + NODE_H)], color=tone.stroke)
    canvas.line([(left + value_w, y), (left + value_w, y + NODE_H)], color=tone.stroke)
    canvas.text(left + value_w / 2, y + NODE_H / 2, value, TextStyle(mono=True, color=tone.text))
    return width


def _wrap_arrows(
    canvas: Canvas, x: float, end: float, y: float, y_next: float, y_prev: float,
) -> None:
    """Cierra en círculo una lista doble con centinela que va de x a end."""
    top, bottom = y - WRAP_GAP, y + NODE_H + WRAP_GAP
    canvas.arrow([(end - POINTER_W / 2, y_next), (end + WRAP_GAP, y_next),
                  (end + WRAP_GAP, top), (x - WRAP_GAP, top), (x - WRAP_GAP, y_next),
                  (x, y_next)], color=INK)
    canvas.arrow([(x + POINTER_W / 2, y_prev), (x - 2 * WRAP_GAP, y_prev),
                  (x - 2 * WRAP_GAP, bottom), (end + 2 * WRAP_GAP, bottom),
                  (end + 2 * WRAP_GAP, y_prev), (end, y_prev)], color=INK)


def _terminator(canvas: Canvas, end: float, y: float, gap: float, text: str) -> float:
    """Flecha desde el último puntero hasta `text`; devuelve el borde derecho del texto."""
    canvas.arrow([(end - POINTER_W / 2, y), (end + gap - TERMINATOR_GAP, y)], color=INK)
    style = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="start")
    canvas.text(end + gap - TERMINATOR_TEXT_GAP, y, text, style)
    return end + gap + text_width(text, SMALL_SIZE, mono=True)


def _pointers(
    canvas: Canvas, x: float, y: float, w: float, ys: tuple[float, float], *,
    doubly: bool, null_next: bool, null_prev: bool,
) -> None:
    """Punto de cada puntero del nodo en x, o la casilla tachada si es nulo."""
    y_next, y_prev = ys
    if null_next:
        _null(canvas, x + w - POINTER_W, y, POINTER_W, NODE_H)
    else:
        _dot(canvas, x + w - POINTER_W / 2, y_next)
    if null_prev:
        _null(canvas, x, y, POINTER_W, NODE_H)
    elif doubly:
        _dot(canvas, x + POINTER_W / 2, y_prev)


def linked_list(
    canvas: Canvas, x: float, y: float, values: Sequence[str], *,
    doubly: bool = False, sentinel: bool = False, terminator: str = "None",
    tones: Mapping[int, Tone] | None = None, value_w: float = VALUE_W, gap: float = LINK_GAP,
) -> float:
    """Nodos en fila desde (x, y), enlazados de izquierda a derecha; devuelve el ancho total.

    Con `sentinel`, el primer nodo es un centinela sin valor (gris y discontinuo). En una lista
    doble con centinela, el último nodo vuelve al centinela por arriba (siguiente) y el centinela
    apunta al último por abajo (anterior). En una lista simple, el último puntero acaba en
    `terminator`, o tachado si es "". En una lista doble sin centinela, el siguiente del último
    y el anterior del primero van tachados.
    """
    tones = tones or {}
    labels = ["", *values] if sentinel else list(values)
    w = node_width(doubly=doubly, value_w=value_w)
    step = w + gap
    y_next = y + NODE_H / 3 if doubly else y + NODE_H / 2
    y_prev = y + 2 * NODE_H / 3
    closed = doubly and sentinel
    for i, text in enumerate(labels):
        nx = x + i * step
        is_sentinel = sentinel and i == 0
        tone = MUTED if is_sentinel else tones.get(i - 1 if sentinel else i, PLAIN)
        list_node(canvas, nx, y, text, doubly=doubly, tone=tone, value_w=value_w,
                  dashed=is_sentinel)
        is_last = i + 1 == len(labels)
        null_next = is_last and not closed and (doubly or not terminator)
        _pointers(canvas, nx, y, w, (y_next, y_prev), doubly=doubly,
                  null_next=null_next, null_prev=doubly and not closed and i == 0)
        if not is_last:
            canvas.arrow([(nx + w - POINTER_W / 2, y_next), (nx + step, y_next)], color=INK)
            if doubly:
                canvas.arrow([(nx + step + POINTER_W / 2, y_prev), (nx + w, y_prev)], color=INK)
    end = x + (len(labels) - 1) * step + w
    if closed:
        _wrap_arrows(canvas, x, end, y, y_next, y_prev)
    elif not doubly and terminator:
        return _terminator(canvas, end, y_next, gap, terminator) - x
    return end - x


def chained_table(
    canvas: Canvas, x: float, y: float, buckets: Sequence[Sequence[str]], *,
    value_w: float = VALUE_W, tones: Mapping[str, Tone] | None = None,
) -> tuple[float, float]:
    """Casillas en columna (índices a la izquierda) y la cadena de cada una a la derecha.

    Devuelve el ancho y el alto usados desde (x, y), sin contar los índices.
    """
    tones = tones or {}
    width: float = SLOT_W
    for row, chain in enumerate(buckets):
        sy = y + row * (NODE_H + SLOT_GAP)
        canvas.rect(x, sy, SLOT_W, NODE_H, radius=0)
        canvas.text(x - SLOT_INDEX_GAP, sy + NODE_H / 2, str(row), HEADER_END_STYLE)
        if not chain:
            _null(canvas, x, sy, SLOT_W, NODE_H)
            continue
        _dot(canvas, x + SLOT_W / 2, sy + NODE_H / 2)
        start = x + SLOT_W + LINK_GAP
        canvas.arrow([(x + SLOT_W / 2, sy + NODE_H / 2), (start, sy + NODE_H / 2)], color=INK)
        chain_tones = {i: tones[k] for i, k in enumerate(chain) if k in tones}
        used = linked_list(canvas, start, sy, chain, terminator="", tones=chain_tones,
                           value_w=value_w)
        width = max(width, start + used - x)
    height = len(buckets) * (NODE_H + SLOT_GAP) - SLOT_GAP
    return width, height


def part_label(canvas: Canvas, x: float, y: float, text: str, *, anchor: str = "start") -> None:
    """Rótulo azul de una parte de la figura (cabeza, raíz, centinela…)."""
    label(canvas, x, y, text, color=BLUE, anchor=anchor, weight="600")


__all__ = [
    "LINK_GAP", "NODE_H", "POINTER_W", "VALUE_W", "chained_table", "linked_list",
    "list_node", "node_width", "part_label", "wrap_depth",
]
