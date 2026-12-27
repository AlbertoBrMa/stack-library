"""Capítulo 19: distancias del BFS en un laberinto y un camino mínimo."""

from collections import deque

from figures.dsa import Cell
from figures.dsa_graphs import WALL, cell_grid
from figures.style import ACCENT, WARM, Tone

MAZE = ["S.#.....", ".##.###.", "....#...", ".##...#M"]
CELL = 44
X, Y = 10, 10


def distances() -> tuple[dict[Cell, int], dict[Cell, Cell]]:
    dist: dict[Cell, int] = {(0, 0): 0}
    parent: dict[Cell, Cell] = {}
    queue = deque([(0, 0)])
    while queue:
        r, c = queue.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            inside = 0 <= nr < len(MAZE) and 0 <= nc < len(MAZE[0])
            if inside and MAZE[nr][nc] != "#" and (nr, nc) not in dist:
                dist[nr, nc] = dist[r, c] + 1
                parent[nr, nc] = (r, c)
                queue.append((nr, nc))
    return dist, parent


def draw() -> str:
    from figures.svg import Canvas

    dist, parent = distances()
    goal = (len(MAZE) - 1, len(MAZE[0]) - 1)
    path = [goal]
    while path[-1] in parent:
        path.append(parent[path[-1]])
    cells = [[("S" if (r, c) == (0, 0) else f"{dist[r, c]}") if ch != "#" else ""
              for c, ch in enumerate(row)] for r, row in enumerate(MAZE)]
    cells[goal[0]][goal[1]] = f"M {dist[goal]}"
    tones: dict[Cell, Tone] = {}
    for r, row in enumerate(MAZE):
        for c, ch in enumerate(row):
            if ch == "#":
                tones[r, c] = WALL
    for cell in path:
        tones[cell] = ACCENT
    tones[goal] = WARM
    canvas = Canvas(2 * X + len(MAZE[0]) * CELL, 2 * Y + len(MAZE) * CELL)
    cell_grid(canvas, X, Y, cells, cell=CELL, tones=tones)
    return canvas.render()
