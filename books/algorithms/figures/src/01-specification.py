"""Capítulo 1: una especificación (entrada y precondición, algoritmo, salida y postcondición)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, WARM

BOX_Y = 30
BOX_H = 70


def draw() -> str:
    d = BlockDiagram(600, 200)
    pre = ["precondición: lo que el", "algoritmo puede suponer"]
    post = ["postcondición: lo que", "el algoritmo promete"]
    entrada = d.box(10, BOX_Y, 170, BOX_H, "entrada", pre)
    algoritmo = d.box(225, BOX_Y, 150, BOX_H, "algoritmo", ["pasos finitos", "que terminan"],
                      tone=ACCENT)
    salida = d.box(420, BOX_Y, 170, BOX_H, "salida", post)
    d.arrow(entrada.right(), algoritmo.left())
    d.arrow(algoritmo.right(), salida.left())
    comprobar = d.box(225, 140, 150, 44, "comprobar", tone=WARM)
    d.arrow(entrada.bottom(), (entrada.bottom()[0], comprobar.left()[1]), comprobar.left(),
            dashed=True, color=MUTE)
    d.arrow(salida.bottom(), (salida.bottom()[0], comprobar.right()[1]), comprobar.right(),
            dashed=True, color=MUTE)
    d.label(300, 122, "la postcondición relaciona entrada y salida")
    return d.svg()
