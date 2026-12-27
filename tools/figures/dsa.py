"""Piezas de *Estructuras de datos y algoritmos*: arrays, árboles y grafos.

- `array_row` dibuja una fila de casillas con índices, casillas destacadas y punteros.
- `Node` + `tree_layout` colocan un árbol (hojas a intervalos iguales, cada padre centrado sobre
  sus hijos) y `draw_tree` lo dibuja.
- `draw_graph` dibuja nodos circulares en posiciones dadas y aristas con o sin sentido y peso.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from figures.style import (
    ACCENT,
    BG,
    BLUE,
    FONT_SIZE,
    INK,
    MUTE,
    PLAIN,
    SMALL_SIZE,
    Tone,
    text_width,
)
from figures.svg import Canvas, Point, TextStyle, shorten

type Cell = tuple[int, int]

HIGHLIGHT: Tone = ACCENT
FAINT: Tone = Tone(BG, MUTE, MUTE)

CELL_W = 40
CELL_H = 34
# Separación entre una fila de casillas (o la cola de un puntero) y sus índices o nombres.
ARRAY_LABEL_GAP = 10
POINTER_LEN = 26
# Hueco entre la punta de un puntero y la casilla a la que apunta.
ARROW_CLEARANCE = 3
DOT_R = 3
NODE_R = 17
TREE_LEVEL_GAP = 62
LEAF_GAP = 46
# Desplazamiento del rótulo de una arista respecto a su punto medio.
EDGE_LABEL_DX = 6
EDGE_LABEL_DY = 4
# Desplazamiento de la nota de un nodo respecto a la esquina de arriba a la derecha.
NOTE_DX = 3
NOTE_DY = 2
WEIGHT_PAD = 3
WEIGHT_H = 18
# Hasta esta longitud, la etiqueta de un nodo cabe en el círculo con la letra normal.
SHORT_LABEL = 3

# Índices, cabeceras de filas y columnas, rótulos de casillas.
HEADER_STYLE = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True)
HEADER_END_STYLE = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="end")
POINTER_STYLE = TextStyle(size=SMALL_SIZE, color=BLUE, weight="600", mono=True)


def label(
    canvas: Canvas, x: float, y: float, text: str, *,
    color: str = MUTE, anchor: str = "middle", weight: str = "normal",
) -> None:
    """Rótulo pequeño de una figura; los módulos lo envuelven con sus colores por defecto."""
    canvas.text(x, y, text, TextStyle(size=SMALL_SIZE, color=color, weight=weight, anchor=anchor))


def array_row(
    canvas: Canvas, x: float, y: float, values: Sequence[str], *,
    cell_w: float = CELL_W, tones: Mapping[int, Tone] | None = None,
    indices: bool = True, first_index: int = 0,
    pointers: Mapping[int, str] | None = None, below: bool = False,
) -> float:
    """Fila de casillas con su esquina superior izquierda en (x, y); devuelve su ancho.

    `tones` destaca casillas por posición; `pointers` pone una flecha con su nombre encima de
    las casillas indicadas (debajo si `below`). Los índices van encima, o debajo si los punteros
    ocupan el lado de arriba.
    """
    tones = tones or {}
    pointers = pointers or {}
    for i, value in enumerate(values):
        tone = tones.get(i, PLAIN)
        cx = x + i * cell_w
        canvas.rect(cx, y, cell_w, CELL_H, tone=tone, radius=0)
        canvas.text(cx + cell_w / 2, y + CELL_H / 2, value, TextStyle(mono=True, color=tone.text))
        if indices:
            pointers_above = bool(pointers) and not below
            iy = y + CELL_H + ARRAY_LABEL_GAP if pointers_above else y - ARRAY_LABEL_GAP
            canvas.text(cx + cell_w / 2, iy, str(first_index + i), HEADER_STYLE)
    for i, label in pointers.items():
        px = x + i * cell_w + cell_w / 2
        if below:
            tail, tip = (px, y + CELL_H + POINTER_LEN), (px, y + CELL_H + ARROW_CLEARANCE)
            text_y = tail[1] + ARRAY_LABEL_GAP
        else:
            tail, tip = (px, y - POINTER_LEN), (px, y - ARROW_CLEARANCE)
            text_y = tail[1] - ARRAY_LABEL_GAP
        canvas.arrow([tail, tip], color=BLUE)
        canvas.text(px, text_y, label, POINTER_STYLE)
    return len(values) * cell_w


@dataclass
class Node:
    """Nodo de un árbol para dibujar. `note` sale en pequeño junto al nodo (altura, color…)."""

    label: str
    children: list["Node | None"] = field(default_factory=list)
    tone: Tone = PLAIN
    note: str = ""
    edge_label: str = ""


@dataclass(frozen=True)
class Placed:
    node: Node
    x: float
    y: float
    parent: "Placed | None"


def tree_layout(
    root: Node, *, leaf_gap: float = LEAF_GAP, level_gap: float = TREE_LEVEL_GAP,
) -> list[Placed]:
    """Posiciones relativas (la hoja de más a la izquierda en x = 0, la raíz en y = 0).

    Un hijo `None` ocupa sitio pero no se dibuja: así un árbol binario conserva qué hijo es el
    izquierdo y cuál el derecho. Los padres van antes que sus hijos en la lista.
    """
    xs: dict[int, float] = {}
    next_leaf = [0.0]

    def place_x(node: Node | None) -> float:
        real = [c for c in node.children if c is not None] if node else []
        if node is None or not real:
            x = next_leaf[0]
            next_leaf[0] += leaf_gap
        else:
            child_xs = [place_x(child) for child in node.children]
            x = (child_xs[0] + child_xs[-1]) / 2
        if node is not None:
            xs[id(node)] = x
        return x

    place_x(root)
    placed: list[Placed] = []

    def collect(node: Node, depth: int, parent: Placed | None) -> None:
        here = Placed(node, xs[id(node)], depth * level_gap, parent)
        placed.append(here)
        for child in node.children:
            if child is not None:
                collect(child, depth + 1, here)

    collect(root, 0, None)
    return placed


def tree_size(root: Node, **gaps: float) -> tuple[float, float]:
    """Ancho y alto que ocupan los centros de los nodos (sin contar su radio)."""
    items = tree_layout(root, **gaps)
    return max(p.x for p in items), max(p.y for p in items)


def node_circle(
    canvas: Canvas, x: float, y: float, label: str, *, tone: Tone = PLAIN, r: float = NODE_R,
) -> None:
    canvas.circle(x, y, r, fill=tone.fill, stroke=tone.stroke)
    size = FONT_SIZE if len(label) <= SHORT_LABEL else SMALL_SIZE
    canvas.text(x, y, label, TextStyle(size=size, mono=True, color=tone.text))


def draw_tree(
    canvas: Canvas, root: Node, x: float, y: float, *, r: float = NODE_R, **gaps: float,
) -> None:
    """Dibuja el árbol con la hoja izquierda en x y la raíz en y (centros de los nodos)."""
    items = tree_layout(root, **gaps)
    for p in items:
        if p.parent is not None:
            a = (x + p.parent.x, y + p.parent.y)
            b = (x + p.x, y + p.y)
            canvas.line([shorten(a, b, r), shorten(b, a, r)], color=INK)
            if p.node.edge_label:
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                side = -1 if b[0] < a[0] else 1
                anchor = "end" if side < 0 else "start"
                style = TextStyle(size=SMALL_SIZE, color=MUTE, anchor=anchor)
                label_at = (mid[0] + side * EDGE_LABEL_DX, mid[1] - EDGE_LABEL_DY)
                canvas.text(*label_at, p.node.edge_label, style)
    for p in items:
        node_circle(canvas, x + p.x, y + p.y, p.node.label, tone=p.node.tone, r=r)
        if p.node.note:
            canvas.text(x + p.x + r + NOTE_DX, y + p.y - r + NOTE_DY, p.node.note,
                        TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))


@dataclass(frozen=True)
class Edge:
    a: str
    b: str
    label: str = ""
    directed: bool = False
    color: str = INK
    width: float = 1.5
    dashed: bool = False
    bend: float = 0.0


def _edge_points(pa: Point, pb: Point, r: float, bend: float) -> tuple[Point, Point, Point]:
    """Extremos sobre los círculos y punto medio (desplazado `bend` en perpendicular)."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    mid = ((pa[0] + pb[0]) / 2 - uy * bend, (pa[1] + pb[1]) / 2 + ux * bend)
    start = (pa[0] + ux * r, pa[1] + uy * r)
    end = (pb[0] - ux * r, pb[1] - uy * r)
    return start, mid, end


def draw_graph(
    canvas: Canvas, nodes: Mapping[str, Point], edges: Sequence[Edge], *,
    tones: Mapping[str, Tone] | None = None, r: float = NODE_R,
) -> None:
    """Grafo con nodos en posiciones absolutas; los pesos van sobre un recuadro del fondo."""
    tones = tones or {}
    for e in edges:
        start, mid, end = _edge_points(nodes[e.a], nodes[e.b], r, e.bend)
        points = [start, mid, end] if e.bend else [start, end]
        if e.directed:
            canvas.arrow(points, color=e.color, width=e.width, dashed=e.dashed)
        else:
            canvas.line(points, color=e.color, width=e.width, dashed=e.dashed)
        if e.label:
            w = text_width(e.label, SMALL_SIZE, mono=True) + 2 * WEIGHT_PAD
            canvas.backdrop(mid[0] - w / 2, mid[1] - WEIGHT_H / 2, w, WEIGHT_H, radius=3)
            style = TextStyle(size=SMALL_SIZE, mono=True, color=e.color)
            canvas.text(mid[0], mid[1], e.label, style)
    for name, (x, y) in nodes.items():
        node_circle(canvas, x, y, name, tone=tones.get(name, PLAIN), r=r)


__all__ = [
    "CELL_H", "CELL_W", "DOT_R", "FAINT", "HEADER_END_STYLE", "HEADER_STYLE", "HIGHLIGHT",
    "NODE_R", "Cell", "Edge", "Node", "Placed", "array_row", "draw_graph", "draw_tree", "label",
    "node_circle", "tree_layout", "tree_size",
]
