"""Capítulo 25: las importaciones de la app van en una sola dirección, hacia los módulos hoja."""

from itertools import pairwise

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, PLAIN, WARM

X = 10
BOX_W = 190
BOX_H = 40
STEP = 66
CONFIG_X = 300
CONFIG_W = 190
CHAIN = ["main", "libros.router", "libros.servicio", "libros.repositorio", "libros.modelos"]


def draw() -> str:
    d = BlockDiagram(CONFIG_X + CONFIG_W + 10, 10 + STEP * (len(CHAIN) - 1) + BOX_H + 10)
    boxes = []
    for index, name in enumerate(CHAIN):
        tone = ACCENT if index == 0 else PLAIN
        boxes.append(d.box(X, 10 + index * STEP, BOX_W, BOX_H, name, tone=tone, mono=True))
    for upper, lower in pairwise(boxes):
        d.arrow(upper.bottom(), lower.top(), color=BLUE)
    config_y = 10 + STEP / 2
    config = d.box(CONFIG_X, config_y, CONFIG_W, BOX_H, "config", tone=WARM, mono=True)
    elbows = ((boxes[0], 0.3, CONFIG_X - 50), (boxes[1], 0.7, CONFIG_X - 30))
    for source, t, elbow in elbows:
        start, end = source.right(), config.left(t)
        d.arrow(start, (elbow, start[1]), (elbow, end[1]), end, color=BLUE)
    note_x = CONFIG_X + CONFIG_W / 2
    note_y = config.y + BOX_H + 26
    for row, line in enumerate(["config, db y dependencias", "no importan nada de la app"]):
        d.label(note_x, note_y + row * 18, line, color=MUTE)
    d.label(note_x, note_y + 58, "cada flecha: «importa a»", color=MUTE)
    return d.svg()
