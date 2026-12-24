"""Capítulo 7: la RAM como matriz de celdas, con el decodificador que activa una fila."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN

ROWS = 4
COLUMNS = 4
CELL_W = 64
CELL_H = 30
FIRST_X = 210
PITCH_X = 96
FIRST_Y = 70
PITCH_Y = 48
DECODER_X = 20
DECODER_W = 104
BIT_LABEL_Y = FIRST_Y + ROWS * PITCH_Y + 24


def draw() -> str:
    width = FIRST_X + COLUMNS * PITCH_X - (PITCH_X - CELL_W) + 16
    d = BlockDiagram(width, BIT_LABEL_Y + 40)
    rows_top = FIRST_Y - 10
    rows_h = (ROWS - 1) * PITCH_Y + CELL_H + 20
    decoder = d.box(DECODER_X, rows_top, DECODER_W, rows_h, "decodificador", ["2 bits → 4 filas"])
    d.arrow((decoder.top()[0], 18), decoder.top())
    d.label(decoder.top()[0] + 8, 14, "dirección", anchor="start", color=INK)
    for column in range(COLUMNS):
        x = FIRST_X + column * PITCH_X + CELL_W / 2
        d.label(x, FIRST_Y - 24, f"columna {column}")
        d.arrow((x, FIRST_Y), (x, BIT_LABEL_Y - 12), color=MUTE)
        d.label(x, BIT_LABEL_Y, f"bit {column}", color=INK, mono=True)
    for row in range(ROWS):
        y = FIRST_Y + row * PITCH_Y
        mid = y + CELL_H / 2
        line_end = FIRST_X + (COLUMNS - 1) * PITCH_X + CELL_W
        d.line((DECODER_X + DECODER_W, mid), (line_end, mid), color=BLUE)
        d.label(DECODER_X + DECODER_W + 8, mid - 10, f"fila {row}", anchor="start", color=BLUE)
        for column in range(COLUMNS):
            x = FIRST_X + column * PITCH_X
            tone = ACCENT if row == 1 else PLAIN
            d.box(x, y, CELL_W, CELL_H, "celda", tone=tone)
    note = "la dirección 1 activa la fila 1 (resaltada); filas: word lines; columnas: bit lines"
    d.label(width / 2, BIT_LABEL_Y + 26, note)
    return d.svg()
