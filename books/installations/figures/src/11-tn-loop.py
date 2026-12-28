"""Capítulo 11: esquema TN-C-S con el bucle de la corriente de defecto."""

from figures.inst_earth import earthing_scheme
from figures.svg import Canvas


def draw() -> str:
    c = Canvas(640, 380)
    earthing_scheme(c, "TN-C-S")
    return c.render()
