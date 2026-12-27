"""Capítulo 23: el índice principal de las pruebas y las versiones que elige el resolutor."""

from figures.dsa import array_row
from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

CELL_W = 44
CELL_H = 34
# paquete: (x, y de la fila de versiones, versiones, elegida)
PACKAGES = {
    "web": (230, 40, ["1.0", "2.0", "2.1"], "2.1"),
    "http": (20, 190, ["1.0", "2.0", "2.5", "3.0"], "2.5"),
    "plantillas": (250, 190, ["1.0", "1.1", "1.2"], "1.2"),
    "json": (470, 190, ["1.0", "1.1"], "1.1"),
    "tls": (42, 340, ["1.0", "1.2", "2.0"], "2.0"),
    "marcas": (272, 340, ["1.0", "2.0"], "2.0"),
}
DEPS = [("web", "http", ">=2.0,<3"), ("web", "plantillas", ">=1.1"), ("web", "json", ">=1"),
        ("http", "tls", ">=1.2"), ("plantillas", "marcas", ">=2")]
NAME = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="start")
RULE = TextStyle(size=SMALL_SIZE, color=BLUE, mono=True, anchor="start")


def chosen_center(name: str) -> tuple[float, float]:
    x, y, versions, chosen = PACKAGES[name]
    return x + versions.index(chosen) * CELL_W + CELL_W / 2, y


def draw() -> str:
    c = Canvas(580, 400)
    for name, (x, y, versions, chosen) in PACKAGES.items():
        c.text(x, y - 12, name, NAME)
        array_row(c, x, y, versions, cell_w=CELL_W, indices=False,
                  tones={versions.index(chosen): ACCENT})
    for a, b, rule in DEPS:
        ax, ay = chosen_center(a)
        bx, by = chosen_center(b)
        start = (ax, ay + CELL_H)
        end = (bx, by - 24)
        c.arrow([start, end], color=BLUE)
        mid_x, mid_y = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        c.backdrop(mid_x + 4, mid_y - 9, len(rule) * 7.6 + 6, 18, radius=3)
        c.text(mid_x + 7, mid_y, rule, RULE)
    return c.render()
