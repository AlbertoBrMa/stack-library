"""Capítulo 22: dominios de dependencia físico y numérico, con r < 1 (arriba) y r > 1 (abajo)."""

from typing import Final

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
NODES: Final = 15                  # nodos por fila, de 0 a 14
STEPS: Final = 4                   # filas de tiempo hasta P
DX: Final = 30.0                   # px entre nodos
DT: Final = 30.0                   # px entre pasos
LEFT: Final = 60.0
ROW0: Final = 46.0                 # px del título a la fila de P
PANEL_H: Final = STEPS * DT + ROW0 + 44.0
CENTRE: Final = NODES // 2
CASES: Final = ((0.5, INK, "r = 0,5: el esquema ve más de lo necesario"),
                (1.5, YEL, "r = 1,5: el esquema no ve todo lo que importa"))
NODE_R: Final = 3.0
HEIGHT: Final = 2 * PANEL_H + 10.0
LABEL: Final = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
NOTE: Final = TextStyle(anchor="middle", size=SMALL_SIZE, color=MUTE)
ROW_LABEL: Final = TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE)
MISSED: Final = TextStyle(anchor="start", size=SMALL_SIZE, color=YEL)


def _node(i: float, n: int, top: float) -> tuple[float, float]:
    return LEFT + i * DX, top + ROW0 + (STEPS - n) * DT


def _panel(c: Canvas, top: float, r: float, color: str, title: str) -> None:
    base_y = _node(0, 0, top)[1]
    reach = STEPS * r
    shade = [_node(CENTRE - reach, 0, top), _node(CENTRE + reach, 0, top),
             (_node(CENTRE + reach, 0, top)[0], base_y + 8), (_node(CENTRE - reach, 0, top)[0],
                                                              base_y + 8)]
    c.polygon(shade, fill=BLUE_BG)
    for n in range(STEPS + 1):
        for i in range(NODES):
            used = abs(i - CENTRE) <= STEPS - n
            c.circle(*_node(i, n, top), NODE_R, fill=color if used else MUTE)
    apex = _node(CENTRE, STEPS, top)
    for side in (-1, 1):
        c.line([apex, _node(CENTRE + side * reach, 0, top)], color=BLUE, width=THIN)
        c.line([apex, _node(CENTRE + side * STEPS, 0, top)], color=color, dashed=True)
    c.text(apex[0] + 8, apex[1] - 10, "P", LABEL)
    c.text(LEFT - 12, base_y, "n = 0", ROW_LABEL)
    c.text(LEFT - 12, apex[1], f"n = {STEPS}", ROW_LABEL)
    c.text(LEFT, top + 8, title, LABEL)
    c.text(_node(CENTRE, 0, top)[0], base_y + 22, "dependencia física (azul): x ± c·t", NOTE)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    for k, (r, color, title) in enumerate(CASES):
        _panel(c, k * PANEL_H, r, color, title)
    tip = _node(CENTRE - STEPS * CASES[1][0], 0, PANEL_H)
    c.arrow([(tip[0], tip[1] + 34.0), (tip[0], tip[1] + 10.0)], color=YEL)
    c.text(tip[0] + 8, tip[1] + 30.0, "sin ver", MISSED)
    return c.render()
