"""Capítulo 20: casillas que cierran Dijkstra y A* (Manhattan) en el mismo mapa."""

import heapq
from collections.abc import Callable

from figures.dsa import Cell
from figures.dsa_graphs import WALL, cell_grid
from figures.style import BLUE_BG, MUTE, SMALL_SIZE, SOLID, WARM, Tone
from figures.svg import Canvas, TextStyle

MAP = ["..............", ".......#......", ".....#.#......", ".....#.#......",
       ".S...#.#....M.", ".....#.#......", ".....#........", ".....#........",
       ".....#........"]
CELL = 30
X = 10
TITLE_H = 28
CLOSED: Tone = Tone(BLUE_BG, MUTE)
type Heuristic = Callable[[Cell, Cell], int]


def find(ch: str) -> Cell:
    return next((r, c) for r, row in enumerate(MAP) for c, x in enumerate(row) if x == ch)


def search(h: Heuristic) -> tuple[set[Cell], list[Cell]]:
    """A* como el del capítulo: devuelve las casillas cerradas y el camino."""
    start, goal = find("S"), find("M")
    g: dict[Cell, int] = {start: 0}
    parent: dict[Cell, Cell] = {}
    closed: set[Cell] = set()
    heap = [(h(start, goal), h(start, goal), start)]
    while heap:
        _, _, u = heapq.heappop(heap)
        if u in closed:
            continue
        closed.add(u)
        if u == goal:
            break
        r, c = u
        for v in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            free = 0 <= v[0] < len(MAP) and 0 <= v[1] < len(MAP[0]) and MAP[v[0]][v[1]] != "#"
            if free and v not in closed and g[u] + 1 < g.get(v, 10**9):
                g[v] = g[u] + 1
                parent[v] = u
                heapq.heappush(heap, (g[v] + h(v, goal), h(v, goal), v))
    path = [goal]
    while path[-1] in parent:
        path.append(parent[path[-1]])
    return closed, path


def zero(a: Cell, b: Cell) -> int:
    return 0


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def panel(canvas: Canvas, y: float, title: str, h: Heuristic) -> None:
    closed, path = search(h)
    tones: dict[Cell, Tone] = dict.fromkeys(closed, CLOSED)
    tones |= dict.fromkeys(path, SOLID)
    for r, row in enumerate(MAP):
        for c, ch in enumerate(row):
            if ch == "#":
                tones[r, c] = WALL
    tones[find("S")] = tones[find("M")] = WARM
    cells = [["S" if ch == "S" else "M" if ch == "M" else "" for ch in row] for row in MAP]
    canvas.text(X, y + 12, f"{title}: {len(closed)} casillas cerradas",
                TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    cell_grid(canvas, X, y + TITLE_H, cells, cell=CELL, tones=tones)


def draw() -> str:
    height = len(MAP) * CELL + TITLE_H
    canvas = Canvas(2 * X + len(MAP[0]) * CELL, 2 * height + 30)
    panel(canvas, 0, "Dijkstra (h = 0)", zero)
    panel(canvas, height + 20, "A* con distancia Manhattan", manhattan)
    return canvas.render()
