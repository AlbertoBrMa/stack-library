"""Capítulo 15: fusionar tres listas ordenadas con un montículo de sus cabezas."""

from figures.dsa import array_row
from figures.dsa_trees import view_title
from figures.style import ACCENT, BLUE, MUTED, WARM
from figures.svg import Canvas, TextStyle

LISTS = [["1", "4", "9"], ["2", "3", "10"], ["5", "6", "7"]]


def draw() -> str:
    c = Canvas(620, 250)
    view_title(c, 70, 24, "listas ordenadas")
    for i, values in enumerate(LISTS):
        y = 50 + i * 64
        view_title(c, 14, y + 17, f"{i}", anchor="start")
        array_row(c, 30, y, values, indices=False, tones={0: ACCENT})
    view_title(c, 330, 24, "montículo (valor, lista)")
    heap = [(330, 70, "1, 0"), (270, 150, "2, 1"), (390, 150, "5, 2")]
    c.line([(330, 86), (270, 134)])
    c.line([(330, 86), (390, 134)])
    for x, y, text in heap:
        c.rect(x - 32, y - 16, 64, 32, tone=ACCENT if text.startswith("1") else MUTED)
        c.text(x, y, text, TextStyle(mono=True))
    c.arrow([(150, 67), (296, 70)], color=BLUE)
    view_title(c, 520, 24, "salida")
    array_row(c, 500, 50, ["1"], indices=False, tones={0: WARM})
    c.arrow([(364, 70), (498, 67)], color=BLUE)
    view_title(c, 330, 222, "al salir el 1 de la lista 0, entra su siguiente, el 4")
    return c.render()
