"""Capítulo 3: la red de referencia con sus tres zonas de tensión y sus bases."""

from figures.grid_basics import HEIGHT, WIDTH, reference_network
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    reference_network(c, zones=True)
    return c.render()
