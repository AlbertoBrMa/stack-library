"""Capítulo 10: un chunk de glibc, con su cabecera de 8 bytes y los tres bits de indicadores."""

from figures.style import ACCENT, BLUE, MUTE, PLAIN, SMALL_SIZE
from figures.svg import Canvas, TextStyle

X = 140
SIZE_W = 210
FLAG_W = 32
HEADER_H = 40
DATA_H = 74
TOP = 30
FLAGS = ["A", "M", "P"]
LEGEND = [
    "P = el chunk anterior está en uso",
    "M = viene de mmap",
    "A = no es de la arena principal",
]


def draw() -> str:
    width = X + SIZE_W + FLAG_W * len(FLAGS)
    canvas = Canvas(width + 170, TOP + HEADER_H + DATA_H + 24 + 20 * len(LEGEND))
    ruler = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True)
    canvas.text(X + 12, TOP - 10, "63", ruler)
    canvas.text(X + SIZE_W - 12, TOP - 10, "3", ruler)
    canvas.rect(X, TOP, SIZE_W, HEADER_H, tone=ACCENT, radius=0)
    canvas.text(X + SIZE_W / 2, TOP + HEADER_H / 2, "tamaño del chunk")
    for index, flag in enumerate(FLAGS):
        x = X + SIZE_W + index * FLAG_W
        canvas.rect(x, TOP, FLAG_W, HEADER_H, tone=ACCENT, radius=0)
        canvas.text(x + FLAG_W / 2, TOP + HEADER_H / 2, flag, TextStyle(weight="700"))
        canvas.text(x + FLAG_W / 2, TOP - 10, str(len(FLAGS) - 1 - index), ruler)
    note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    canvas.text(width + 12, TOP + HEADER_H / 2, "8 bytes de cabecera", note)
    data_top = TOP + HEADER_H
    canvas.rect(X, data_top, width - X, DATA_H, tone=PLAIN, radius=0)
    canvas.text(X + 14, data_top + 22, "tus datos …", TextStyle(anchor="start"))
    canvas.arrow([(X - 70, data_top), (X - 2, data_top)], color=BLUE)
    label = TextStyle(color=BLUE, weight="600", size=SMALL_SIZE, anchor="end")
    canvas.text(X - 76, data_top - 8, "malloc", label)
    canvas.text(X - 76, data_top + 8, "devuelve", label)
    legend = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    y = data_top + DATA_H + 22
    for line in LEGEND:
        canvas.text(X, y, line, legend)
        y += 20
    return canvas.render()
