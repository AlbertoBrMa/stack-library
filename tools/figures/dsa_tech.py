"""Piezas de la parte de técnicas de *Estructuras de datos y algoritmos*.

- `dp_table` dibuja una tabla de programación dinámica con cabeceras y casillas destacadas.
- `myers_levels`, `frontier` y `myers_path` calculan los frentes y el camino del algoritmo de
  Myers, y `edit_graph` dibuja el grafo de edición de dos secuencias con un camino encima.
- `skip_list` dibuja una skip list por niveles y, si se pide, el camino de una búsqueda.
"""

import itertools
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from figures.dsa import DOT_R, HEADER_STYLE, Cell
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, Tone
from figures.svg import Canvas, Point, TextStyle

DP_CELL_W = 34
DP_CELL_H = 28
GRID_STEP = 50
SKIP_NODE_W = 44
SKIP_LEVEL_H = 30
SKIP_GAP = 26
# Distancia de la base de la skip list a los rótulos de las columnas.
SKIP_LABEL_GAP = 14
# Los enlaces salen esto antes del borde derecho de su columna; las bajadas, esto otro.
SKIP_LINK_INSET = 6
SKIP_DROP_INSET = 10
# Lo que se separa una bajada de los enlaces de los dos niveles.
SKIP_DROP_PAD = 4


def dp_table(
    canvas: Canvas, x: float, y: float, row_heads: Sequence[str], col_heads: Sequence[str],
    cells: Sequence[Sequence[str]], *, highlight: Collection[Cell] = (),
    tone: Tone = ACCENT, cell_w: float = DP_CELL_W, cell_h: float = DP_CELL_H,
) -> tuple[float, float]:
    """Tabla con la esquina de las casillas en (x, y); las cabeceras van a la izquierda y arriba.

    `highlight` son pares (fila, columna) que se pintan con `tone`. Devuelve ancho y alto de la
    zona de casillas.
    """
    for j, head in enumerate(col_heads):
        canvas.text(x + (j + 0.5) * cell_w, y - cell_h / 2, head, HEADER_STYLE)
    for i, head in enumerate(row_heads):
        canvas.text(x - cell_w / 2, y + (i + 0.5) * cell_h, head, HEADER_STYLE)
    for i, row in enumerate(cells):
        for j, value in enumerate(row):
            chosen = tone if (i, j) in highlight else PLAIN
            cx, cy = x + j * cell_w, y + i * cell_h
            canvas.rect(cx, cy, cell_w, cell_h, tone=chosen, radius=0, width=1)
            style = TextStyle(mono=True, color=chosen.text, weight="600" if chosen != PLAIN
                              else "normal")
            canvas.text(cx + cell_w / 2, cy + cell_h / 2, value, style)
    return len(cells[0]) * cell_w if cells else 0, len(cells) * cell_h


def myers_levels(a: Sequence[str], b: Sequence[str]) -> list[dict[int, int]]:
    """Copia de v (la x más lejana de cada diagonal k = x - y) al acabar cada nivel d."""
    n, m = len(a), len(b)
    v = {1: 0}
    levels: list[dict[int, int]] = []
    for d in range(n + m + 1):
        for k in range(-d, d + 1, 2):
            x = v[k + 1] if k == -d or (k != d and v[k - 1] < v[k + 1]) else v[k - 1] + 1
            while x < n and x - k < m and a[x] == b[x - k]:
                x += 1
            v[k] = x
            if x >= n and x - k >= m:
                last = {kk: xx for kk, xx in v.items() if kk <= k or (kk - d) % 2}
                levels.append(last)
                return levels
        levels.append(dict(v))
    return levels


def frontier(levels: Sequence[dict[int, int]], d: int) -> dict[int, int]:
    """Los puntos alcanzados en el nivel d: diagonal k y su x."""
    return {k: levels[d][k] for k in range(-d, d + 1, 2) if k in levels[d]}


def myers_path(a: Sequence[str], b: Sequence[str]) -> list[tuple[int, int]]:
    """Esquinas del camino mínimo que reconstruye Myers, de (0, 0) a (len(a), len(b))."""
    levels = myers_levels(a, b)
    x, y = len(a), len(b)
    points = [(x, y)]
    for d in range(len(levels) - 1, 0, -1):
        prev = levels[d - 1]
        k = x - y
        down = k == -d or (k != d and prev[k - 1] < prev[k + 1])
        k_prev = k + 1 if down else k - 1
        x_prev = prev[k_prev]
        y_prev = x_prev - k_prev
        corner = (x_prev, y_prev + 1) if down else (x_prev + 1, y_prev)
        points += [corner, (x_prev, y_prev)]
        x, y = x_prev, y_prev
    points.append((0, 0))
    unique = [p for i, p in enumerate(points) if i == 0 or p != points[i - 1]]
    return unique[::-1]


@dataclass(frozen=True)
class GridGeometry:
    x: float
    y: float
    step: float

    def at(self, gx: float, gy: float) -> Point:
        return self.x + gx * self.step, self.y + gy * self.step


def _grid_labels(canvas: Canvas, g: GridGeometry, a: Sequence[str], b: Sequence[str]) -> None:
    for i, ch in enumerate(a):
        canvas.text(*g.at(i + 0.5, -0.45), ch, TextStyle(mono=True, weight="600"))
    for j, ch in enumerate(b):
        canvas.text(*g.at(-0.45, j + 0.5), ch, TextStyle(mono=True, weight="600"))


def edit_graph(
    canvas: Canvas, x: float, y: float, a: Sequence[str], b: Sequence[str], *,
    step: float = GRID_STEP, path: Sequence[tuple[int, int]] = (),
) -> GridGeometry:
    """Cuadrícula de (len(a) + 1) por (len(b) + 1) puntos con su esquina en (x, y).

    `a` va en horizontal (rótulos arriba) y `b` en vertical (a la izquierda). Las diagonales
    gratis salen en gris; el camino, en azul y grueso.
    """
    g = GridGeometry(x, y, step)
    n, m = len(a), len(b)
    _grid_labels(canvas, g, a, b)
    for i in range(n + 1):
        canvas.line([g.at(i, 0), g.at(i, m)], color=MUTE, width=1)
    for j in range(m + 1):
        canvas.line([g.at(0, j), g.at(n, j)], color=MUTE, width=1)
    for i, ch_a in enumerate(a):
        for j, ch_b in enumerate(b):
            if ch_a == ch_b:
                canvas.line([g.at(i, j), g.at(i + 1, j + 1)], color=MUTE, width=1.5)
    if path:
        canvas.line([g.at(px, py) for px, py in path], color=BLUE, width=4)
    for i in range(n + 1):
        for j in range(m + 1):
            canvas.circle(*g.at(i, j), DOT_R, fill=INK)
    return g


def skip_list(
    canvas: Canvas, x: float, y: float, keys: Sequence[int], heights: Sequence[int], *,
    search: Sequence[tuple[int, int]] = (),
) -> float:
    """Skip list con la cabecera a la izquierda y el nivel 1 abajo, en y + altura total.

    `heights[i]` es el número de niveles de `keys[i]`. `search` es el camino de una búsqueda como
    pares (posición, nivel), con -1 para la cabecera; se dibuja en azul. Devuelve la altura.
    """
    top = max(heights)
    total_h = top * SKIP_LEVEL_H

    def column_x(pos: int) -> float:
        return x + (pos + 1) * (SKIP_NODE_W + SKIP_GAP)

    def level_y(level: int) -> float:
        return y + total_h - (level - 0.5) * SKIP_LEVEL_H

    canvas.rect(x, y, SKIP_NODE_W, total_h, tone=PLAIN)
    canvas.text(x + SKIP_NODE_W / 2, y + total_h + SKIP_LABEL_GAP, "cabeza", HEADER_STYLE)
    for pos, (key, height) in enumerate(zip(keys, heights, strict=True)):
        cx = column_x(pos)
        canvas.rect(cx, y + total_h - height * SKIP_LEVEL_H, SKIP_NODE_W,
                    height * SKIP_LEVEL_H, tone=PLAIN)
        canvas.text(cx + SKIP_NODE_W / 2, y + total_h + SKIP_LABEL_GAP, str(key),
                    TextStyle(mono=True, weight="600"))
    on_path = set(itertools.pairwise(search))
    for level in range(1, top + 1):
        prev = -1
        for pos, height in enumerate(heights):
            if height >= level:
                link_y = level_y(level)
                start = (column_x(prev) + SKIP_NODE_W - SKIP_LINK_INSET, link_y)
                hot = ((prev, level), (pos, level)) in on_path
                canvas.arrow([start, (column_x(pos), link_y)],
                             color=BLUE if hot else INK, width=3 if hot else 1.5)
                prev = pos
    for (p1, l1), (p2, l2) in on_path:
        if p1 == p2 and l2 == l1 - 1:
            px = column_x(p1) + SKIP_NODE_W - SKIP_DROP_INSET
            y_from, y_to = level_y(l1) + SKIP_DROP_PAD, level_y(l2) - SKIP_DROP_PAD
            canvas.arrow([(px, y_from), (px, y_to)], color=BLUE, width=3)
    return total_h


__all__ = ["GridGeometry", "dp_table", "edit_graph", "frontier", "myers_levels", "myers_path",
           "skip_list"]
