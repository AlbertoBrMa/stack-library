"""Capítulo 11: esquema TT con el bucle de la corriente de defecto."""

from figures.inst_earth import earthing_scheme
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(640, 380)
    earthing_scheme(c, "TT")
    return c.render()
