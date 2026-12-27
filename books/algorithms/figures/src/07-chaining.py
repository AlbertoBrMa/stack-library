"""Capítulo 7: tabla hash con encadenamiento; cada casilla guarda la lista de sus claves."""

from figures.dsa_linear import chained_table
from figures.svg import Canvas

KEYS = [16, 40, 9, 3, 27, 11, 21, 30]
M = 8


def draw() -> str:
    buckets: list[list[str]] = [[] for _ in range(M)]
    for k in KEYS:
        buckets[k % M].append(str(k))
    c = Canvas(420, 352)
    chained_table(c, 40, 10, buckets)
    return c.render()
