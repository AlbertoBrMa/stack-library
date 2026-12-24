"""Capítulo 3: mapa de Karnaugh de «dígito primo» (0-9) con sus dos grupos, B'C y BD."""

from figures.style import BLUE, FONT_SIZE, INK, MUTE, SMALL_SIZE, YEL, Tone
from figures.svg import Canvas, TextStyle

CELL = 60
X0, Y0 = 96, 74
GRAY = ("00", "01", "11", "10")
# Valor de F y número de fila de la tabla de verdad de cada casilla, en el orden del mapa.
VALUES = ("0011", "0110", "XXXX", "00XX")
INDEXES = ((0, 1, 3, 2), (4, 5, 7, 6), (12, 13, 15, 14), (8, 9, 11, 10))
INSET = 14
INSET_X = 20
OPEN = 9
GROUP_WIDTH = 2.5


def cell_x(col: float) -> float:
    return X0 + col * CELL


def cell_y(row: float) -> float:
    return Y0 + row * CELL


def grid(c: Canvas) -> None:
    head = TextStyle(mono=True, color=MUTE, size=SMALL_SIZE)
    c.text(cell_x(2), Y0 - 44, "CD", TextStyle(mono=True, weight="600"))
    c.text(X0 - 58, cell_y(2), "AB", TextStyle(mono=True, weight="600"))
    for i, code in enumerate(GRAY):
        c.text(cell_x(i + 0.5), Y0 - 18, code, head)
        c.text(X0 - 22, cell_y(i + 0.5), code, head)
    for row in range(4):
        for col in range(4):
            x, y = cell_x(col), cell_y(row)
            value = VALUES[row][col]
            c.rect(x, y, CELL, CELL, tone=Tone("none", INK), radius=0, width=1)
            color = MUTE if value == "X" else INK
            c.text(x + CELL / 2, y + CELL / 2 + 3, value, TextStyle(mono=True, color=color))
            index = TextStyle(size=10.5, color=MUTE, anchor="start")
            c.text(x + 3, y + 8, str(INDEXES[row][col]), index)


def groups(c: Canvas) -> None:
    left, right = cell_x(1) + INSET_X, cell_x(3) - INSET_X
    c.rect(left, cell_y(1) + INSET, right - left, 2 * CELL - 2 * INSET, tone=Tone("none", BLUE),
           radius=14, width=GROUP_WIDTH)
    left, right = cell_x(2) + INSET_X, cell_x(4) - INSET_X
    top = [(left, Y0 - OPEN), (left, cell_y(1) - INSET), (right, cell_y(1) - INSET),
           (right, Y0 - OPEN)]
    bottom = [(left, cell_y(4) + OPEN), (left, cell_y(3) + INSET), (right, cell_y(3) + INSET),
              (right, cell_y(4) + OPEN)]
    for shape in (top, bottom):
        c.line(shape, color=YEL, width=GROUP_WIDTH)


def legend(c: Canvas) -> None:
    x = cell_x(4) + 40
    rows = (
        (YEL, "B'C", "casillas 2, 3, 10 y 11:", "B = 0 y C = 1; el mapa se enrolla"),
        (BLUE, "BD", "casillas 5, 7, 13 y 15:", "B = 1 y D = 1"),
    )
    y = cell_y(0.6)
    for color, term, where, why in rows:
        c.line([(x, y), (x + 22, y)], color=color, width=GROUP_WIDTH + 1)
        c.text(x + 32, y, term, TextStyle(anchor="start", mono=True, weight="700", color=color))
        detail = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
        c.text(x + 32, y + 20, where, detail)
        c.text(x + 32, y + 36, why, detail)
        y += 72
    c.text(x + 11, y, "X", TextStyle(mono=True, color=MUTE))
    note = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
    c.text(x + 32, y, "no importan", note)
    c.text(x + 32, y + 16, "(10-15 no son dígitos)", note)
    c.text(x + 32, y + 34, "número pequeño: fila de la tabla", note)
    c.text(x, cell_y(4) + 4, "F = B'C + BD", TextStyle(anchor="start", mono=True, size=FONT_SIZE,
                                                       weight="700"))


def draw() -> str:
    c = Canvas(cell_x(4) + 300, cell_y(4) + OPEN + 14)
    grid(c)
    groups(c)
    legend(c)
    return c.render()
