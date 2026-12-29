"""Capítulo 9: la ecuación de Laplace en una rejilla: cada nodo, la media de sus cuatro vecinos."""

from figures.em_laplace import node
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL_BG
from figures.svg import Canvas, TextStyle

SIDE = 5                      # nodos por lado
STEP = 62.0                   # px entre nodos
LEFT, TOP = 70.0, 40.0
CENTRE = SIDE // 2
GREY_R = 2.5
MINUS = "\N{MINUS SIGN}"
NEIGHBOURS = {
    (-1, 0): f"V(i{MINUS}1, j)", (1, 0): "V(i+1, j)",
    (0, -1): f"V(i, j{MINUS}1)", (0, 1): "V(i, j+1)",
}
LABEL_GAP = 14.0
LINK_WIDTH = 2.0
CENTRE_R = 6.0
CHAR_PX = 0.5 * SMALL_SIZE    # anchura aproximada de un carácter, para el fondo del rótulo


def at(i: int, j: int) -> tuple[float, float]:
    return LEFT + i * STEP, TOP + (SIDE - 1 - j) * STEP


def grid_lines(c: Canvas) -> None:
    for k in range(SIDE):
        c.line([at(k, 0), at(k, SIDE - 1)], color=MUTE, width=THIN, dashed=True)
        c.line([at(0, k), at(SIDE - 1, k)], color=MUTE, width=THIN, dashed=True)
    for i in range(SIDE):
        for j in range(SIDE):
            c.circle(*at(i, j), GREY_R, fill=MUTE)


def label(c: Canvas, at: tuple[float, float], text: str, anchor: str) -> None:
    """Rótulo con un fondo que tapa las líneas de la rejilla que lo cruzan."""
    width = len(text) * CHAR_PX
    shift = {"start": 0.0, "middle": width / 2, "end": width}[anchor]
    c.backdrop(at[0] - shift - 2, at[1] - 9, width + 4, 18, radius=3)
    c.text(*at, text, TextStyle(anchor=anchor, size=SMALL_SIZE))


def stencil(c: Canvas) -> None:
    centre = at(CENTRE, CENTRE)
    for (di, dj), text in NEIGHBOURS.items():
        p = at(CENTRE + di, CENTRE + dj)
        c.line([centre, p], color=BLUE, width=LINK_WIDTH)
        node(c, p, fill=YEL_BG)
        dx, dy = di * LABEL_GAP, -dj * LABEL_GAP
        anchor = "start" if di > 0 else "end" if di < 0 else "middle"
        offset_y = 1.4 * dy if dj else -LABEL_GAP
        label(c, (p[0] + dx, p[1] + offset_y), text, anchor)
    node(c, centre, fill=BLUE_BG, r=CENTRE_R)
    c.text(centre[0] + 10, centre[1] + 16, "V(i, j)", TextStyle(anchor="start", color=BLUE))


def spacing(c: Canvas) -> None:
    y = at(0, 0)[1] + 22
    a, b = at(0, 0)[0], at(1, 0)[0]
    c.arrow([(a, y), (b, y)], color=INK, width=THIN, start=True)
    c.text((a + b) / 2, y + 14, "h", TextStyle(size=SMALL_SIZE))


def draw() -> str:
    c = Canvas(560, 340)
    grid_lines(c)
    stencil(c)
    spacing(c)
    x = at(SIDE - 1, 0)[0] + 40
    c.text(x, 120, "sin carga:", TextStyle(anchor="start", color=MUTE, size=SMALL_SIZE))
    c.text(x, 145, "V(i, j) = media", TextStyle(anchor="start"))
    c.text(x, 165, "de los cuatro", TextStyle(anchor="start"))
    c.text(x, 185, "vecinos", TextStyle(anchor="start"))
    return c.render()
