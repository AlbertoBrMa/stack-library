"""Capítulo 27: una skip list de cuatro niveles y la búsqueda de la clave 25."""

from figures.dsa_tech import skip_list
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

KEYS = [3, 7, 12, 19, 25, 31, 38, 44]
HEIGHTS = [1, 2, 1, 4, 1, 2, 1, 3]
SEARCH = [(-1, 4), (3, 4), (3, 3), (3, 2), (3, 1), (4, 1)]
X0, Y0, LEVEL_H = 44, 34, 30


def draw() -> str:
    c = Canvas(660, 200)
    height = skip_list(c, X0, Y0, KEYS, HEIGHTS, search=SEARCH)
    label = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
    for level in range(1, 5):
        c.text(X0 - 8, Y0 + height - (level - 0.5) * LEVEL_H, str(level), label)
    c.text(X0 - 8, Y0 - 12, "nivel", label)
    c.text(330, 14, "azul: búsqueda de 25", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
