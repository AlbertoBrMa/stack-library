"""Capítulo 1: esquema unifilar de la red de referencia del libro."""

from figures.grid_basics import HEIGHT, WIDTH, reference_network
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    reference_network(c)
    return c.render()
