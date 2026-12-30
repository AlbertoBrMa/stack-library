"""Eliminación simbólica para las figuras del capítulo 9 de *Álgebra lineal*.

Solo se mira dónde hay números distintos de cero: eliminar un nodo une entre sí a todos sus
vecinos que quedan (el relleno del capítulo 4 de *Sistemas eléctricos de potencia*). Sirve para
matrices simétricas con la diagonal llena, como la de una rejilla de resistencias.
"""

from collections.abc import Iterable, Sequence

type Edge = tuple[int, int]


class OrderError(ValueError):
    def __init__(self) -> None:
        super().__init__("el orden tiene que ser una permutación de los nodos")


def grid_edges(k: int) -> list[Edge]:
    """Aristas de una rejilla de k por k nodos numerados por filas: (0, 0) es 0, (0, 1) es 1…"""
    edges = []
    for r in range(k):
        for c in range(k):
            node = r * k + c
            if c + 1 < k:
                edges.append((node, node + 1))
            if r + 1 < k:
                edges.append((node, node + k))
    return edges


def _neighbours(n: int, edges: Iterable[Edge]) -> list[set[int]]:
    near: list[set[int]] = [set() for _ in range(n)]
    for a, b in edges:
        near[a].add(b)
        near[b].add(a)
    return near


def fill_edges(n: int, edges: Sequence[Edge], order: Sequence[int]) -> set[Edge]:
    """Parejas (con el menor primero) que se rellenan al eliminar los nodos en ese orden."""
    if sorted(order) != list(range(n)):
        raise OrderError
    near = _neighbours(n, edges)
    original = {(min(a, b), max(a, b)) for a, b in edges}
    fill: set[Edge] = set()
    for node in order:
        later = sorted(near[node])
        for i, a in enumerate(later):
            for b in later[i + 1:]:
                if b not in near[a]:
                    near[a].add(b)
                    near[b].add(a)
                    fill.add((min(a, b), max(a, b)))
        for other in later:
            near[other].discard(node)
    return fill - original


def minimum_degree(n: int, edges: Sequence[Edge]) -> list[int]:
    """Orden de grado mínimo; los empates, por el número de nodo más bajo."""
    near = _neighbours(n, edges)
    left = set(range(n))
    order = []
    while left:
        node = min(left, key=lambda k: (len(near[k]), k))
        for a in near[node]:
            near[a] |= near[node] - {a}
            near[a].discard(node)
        left.remove(node)
        order.append(node)
    return order


__all__ = ["Edge", "OrderError", "fill_edges", "grid_edges", "minimum_degree"]
