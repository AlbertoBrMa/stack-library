"""Capítulo 1: los bloques de un enlace de radio, del dato al receptor, con el canal debajo."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, WARM

WIDTH = 640
ROW_Y = 40
BOX_W = 112
BOX_H = 84
CHANNEL = (200, 190, 240, 72)


def draw() -> str:
    d = BlockDiagram(WIDTH, 290)
    data = d.box(0, ROW_Y, BOX_W, BOX_H, "Datos", ["bits o sensor"])
    tx = d.box(128, ROW_Y, BOX_W, BOX_H, "Transmisor", ["modula la", "portadora"], tone=ACCENT)
    ant_tx = d.box(256, ROW_Y, BOX_W, BOX_H, "Antena", ["emite la onda"])
    ant_rx = d.box(384, ROW_Y, BOX_W, BOX_H, "Antena", ["capta la onda"])
    rx = d.box(512, ROW_Y, BOX_W, BOX_H, "Receptor", ["amplifica,", "demodula"], tone=ACCENT)
    channel = d.box(
        *CHANNEL,
        "Canal: el aire",
        ["atenúa con la distancia", "suma ruido e interferencias"],
        tone=WARM,
    )
    d.arrow(data.right(), tx.left())
    d.arrow(tx.right(), ant_tx.left())
    d.arrow(ant_tx.bottom(), (ant_tx.bottom()[0], channel.top()[1]))
    d.arrow((ant_rx.bottom()[0], channel.top()[1]), ant_rx.bottom())
    d.arrow(ant_rx.right(), rx.left())
    d.label(WIDTH - 4, 286, "la señal se recupera si supera al ruido", anchor="end")
    return d.svg()
