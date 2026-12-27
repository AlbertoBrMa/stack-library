"""Capítulo 5: el método del banquero; cada append deja dos monedas que pagan la próxima copia."""

from figures.dsa import CELL_H, array_row
from figures.style import ACCENT, BLUE, MUTED, SMALL_SIZE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

CELL = 34
LEFT = 28
COIN_R = 5


def coins(c: Canvas, x: float, y: float, cells: range) -> None:
    """Dos monedas bajo cada casilla de `cells` de la fila que empieza en x."""
    for i in cells:
        cx = x + i * CELL + CELL / 2
        for dx in (-6, 6):
            c.circle(cx + dx, y, COIN_R, fill=YEL_BG, stroke=YEL)


def draw() -> str:
    c = Canvas(600, 270)
    note = TextStyle(size=SMALL_SIZE, anchor="start")
    top = 46
    c.text(LEFT, 14, "antes: capacidad 8, llena", note)
    array_row(c, LEFT, top, [str(i) for i in range(8)], cell_w=CELL,
              tones={i: ACCENT for i in range(4, 8)})
    coins(c, LEFT, top + CELL_H + 12, range(4, 8))
    mid_x = LEFT + 4 * CELL
    c.arrow([(mid_x, top + CELL_H + 26), (mid_x, top + CELL_H + 74)], color=BLUE)
    c.text(mid_x + 12, top + CELL_H + 50, "duplicar a 16: 8 copias, pagadas con las 8 monedas",
           TextStyle(size=SMALL_SIZE, color=BLUE, anchor="start"))
    bottom = top + CELL_H + 116
    c.text(LEFT, bottom - 32, "después: capacidad 16, entra el 8", note)
    values = [str(i) for i in range(9)] + [""] * 7
    tones = {8: ACCENT, **{i: MUTED for i in range(9, 16)}}
    array_row(c, LEFT, bottom, values, cell_w=CELL, tones=tones)
    coins(c, LEFT, bottom + CELL_H + 12, range(8, 9))
    return c.render()
