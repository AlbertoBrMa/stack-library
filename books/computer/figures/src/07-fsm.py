"""Capítulo 7: una máquina de estados finitos, lógica combinacional más un registro de estado."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, INK, WARM

WIDTH = 580
LEFT = 180
BOX_W = 220
LOOP_LEFT = LEFT - 60
LOOP_RIGHT = LEFT + BOX_W + 60


def draw() -> str:
    d = BlockDiagram(WIDTH, 290)
    logic = d.box(
        LEFT,
        30,
        BOX_W,
        70,
        "lógica combinacional",
        ["calcula el estado siguiente", "y la salida"],
        tone=ACCENT,
    )
    state = d.box(LEFT, 170, BOX_W, 54, "registro de estado", ["flip-flops"], tone=WARM)
    entry_y = logic.y + 20
    d.arrow((14, entry_y), (LEFT, entry_y))
    d.label(14, entry_y - 12, "entrada", anchor="start", color=INK)
    d.arrow((LEFT + BOX_W, entry_y), (WIDTH - 14, entry_y))
    d.label(WIDTH - 14, entry_y - 12, "salida", anchor="end", color=INK)
    back_y = logic.y + 52
    state_y = state.y + state.h / 2
    d.arrow(
        (LEFT + BOX_W, back_y),
        (LOOP_RIGHT, back_y),
        (LOOP_RIGHT, state_y),
        (LEFT + BOX_W, state_y),
        color=BLUE,
    )
    d.label(LOOP_RIGHT + 8, (back_y + state_y) / 2, "estado siguiente", anchor="start", color=BLUE)
    d.arrow((LEFT, state_y), (LOOP_LEFT, state_y), (LOOP_LEFT, back_y), (LEFT, back_y), color=BLUE)
    d.label(LOOP_LEFT - 8, (back_y + state_y) / 2, "estado actual", anchor="end", color=BLUE)
    clock_x = state.bottom()[0]
    d.arrow((clock_x, 262), state.bottom())
    d.label(clock_x + 8, 256, "reloj (captura en cada flanco de subida)", anchor="start", color=INK)
    return d.svg()
