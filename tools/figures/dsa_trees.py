"""Piezas de la parte de árboles de *Estructuras de datos y algoritmos*.

- `KeyNode` + `multiway_layout` colocan un árbol de nodos con varias claves (2-3-4, B-tree,
  B+tree): las hojas, una detrás de otra con su anchura real, y cada padre centrado sobre sus
  hijos. `draw_multiway` lo dibuja con cada hijo colgando del hueco entre dos claves.
- `subtree` dibuja un triángulo con nombre: un subárbol que no importa por dentro (rotaciones).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from figures.dsa import label
from figures.style import INK, PLAIN, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

KEY_W = 34
KEY_H = 30
NODE_GAP = 16
MULTIWAY_LEVEL_GAP = 70
TRIANGLE_W = 44
TRIANGLE_H = 46


@dataclass
class KeyNode:
    """Nodo con varias claves ordenadas; `children` tiene len(keys) + 1 hijos o ninguno."""

    keys: Sequence[str]
    children: list["KeyNode"] = field(default_factory=list)
    tone: Tone = PLAIN
    key_w: float = KEY_W

    @property
    def width(self) -> float:
        return max(len(self.keys), 1) * self.key_w


@dataclass(frozen=True)
class PlacedKeys:
    node: KeyNode
    x: float          # borde izquierdo del nodo
    y: float          # borde de arriba
    parent: "PlacedKeys | None"
    slot: int         # hueco del padre del que cuelga (0 = a la izquierda de la primera clave)


def multiway_layout(
    root: KeyNode, *, node_gap: float = NODE_GAP, level_gap: float = MULTIWAY_LEVEL_GAP,
) -> list[PlacedKeys]:
    """Posiciones relativas: la hoja de más a la izquierda empieza en x = 0 y la raíz, en y = 0."""
    centers: dict[int, float] = {}
    cursor = [0.0]

    def place(node: KeyNode) -> float:
        if not node.children:
            center = cursor[0] + node.width / 2
            cursor[0] += node.width + node_gap
        else:
            child_centers = [place(c) for c in node.children]
            center = (child_centers[0] + child_centers[-1]) / 2
        centers[id(node)] = center
        return center

    place(root)
    placed: list[PlacedKeys] = []

    def collect(node: KeyNode, depth: int, parent: PlacedKeys | None, slot: int) -> None:
        here = PlacedKeys(node, centers[id(node)] - node.width / 2, depth * level_gap, parent, slot)
        placed.append(here)
        for i, child in enumerate(node.children):
            collect(child, depth + 1, here, i)

    collect(root, 0, None, 0)
    shift = -min(p.x for p in placed)
    return [PlacedKeys(p.node, p.x + shift, p.y, p.parent, p.slot) for p in placed]


def multiway_size(root: KeyNode, **gaps: float) -> tuple[float, float]:
    """Ancho y alto totales del árbol dibujado."""
    items = multiway_layout(root, **gaps)
    return max(p.x + p.node.width for p in items), max(p.y for p in items) + KEY_H


def draw_multiway(canvas: Canvas, root: KeyNode, x: float, y: float, **gaps: float) -> None:
    """Dibuja el árbol con su esquina superior izquierda en (x, y)."""
    items = multiway_layout(root, **gaps)
    # Los padres van antes que los hijos, pero las aristas se dibujan primero para quedar debajo.
    shifted = {id(p.node): PlacedKeys(p.node, x + p.x, y + p.y, None, p.slot) for p in items}
    for p in items:
        if p.parent is None:
            continue
        parent = shifted[id(p.parent.node)]
        child = shifted[id(p.node)]
        start = (parent.x + p.slot * parent.node.key_w, parent.y + KEY_H)
        end = (child.x + child.node.width / 2, child.y)
        canvas.line([start, end], color=INK)
    for p in shifted.values():
        node = p.node
        canvas.rect(p.x, p.y, node.width, KEY_H, tone=node.tone, radius=4)
        for i, key in enumerate(node.keys):
            kx = p.x + i * node.key_w
            if i:
                canvas.line([(kx, p.y), (kx, p.y + KEY_H)], color=node.tone.stroke)
            canvas.text(kx + node.key_w / 2, p.y + KEY_H / 2, key,
                        TextStyle(mono=True, color=node.tone.text))


def subtree(canvas: Canvas, x: float, y: float, label: str, *, tone: Tone = PLAIN) -> None:
    """Triángulo con el vértice de arriba en (x, y) y su nombre dentro."""
    half = TRIANGLE_W / 2
    canvas.polygon([(x, y), (x - half, y + TRIANGLE_H), (x + half, y + TRIANGLE_H)],
                   fill=tone.fill, stroke=tone.stroke)
    canvas.text(x, y + TRIANGLE_H * 0.66, label, TextStyle(size=SMALL_SIZE, color=tone.text,
                                                           mono=True))


def view_title(canvas: Canvas, x: float, y: float, text: str, *, anchor: str = "middle") -> None:
    """Rótulo pequeño y gris (títulos de las vistas de una figura)."""
    label(canvas, x, y, text, anchor=anchor)


__all__ = [
    "KEY_H", "KEY_W", "MULTIWAY_LEVEL_GAP", "TRIANGLE_H", "TRIANGLE_W", "KeyNode", "PlacedKeys",
    "draw_multiway", "multiway_layout", "multiway_size", "subtree", "view_title",
]
