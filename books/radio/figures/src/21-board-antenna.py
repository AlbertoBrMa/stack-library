"""Capítulo 21: una antena impresa sobre la placa, con su plano de masa y la red de adaptación."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 560.0
HEIGHT: Final = 370.0
BOARD: Final = (40.0, 20.0, 480.0, 300.0)
GROUND: Final = (40.0, 170.0, 480.0, 150.0)
RADIO_Y: Final = 113.0


def draw() -> str:
    d = BlockDiagram(WIDTH, HEIGHT)
    bx, by, bw, bh = BOARD
    d.canvas.rect(bx, by, bw, bh, tone=PLAIN, radius=10)
    gx, gy, gw, gh = GROUND
    d.canvas.rect(gx, gy, gw, gh, tone=ACCENT)
    d.label(
        gx + 12,
        gy + gh - 12,
        "plano de masa: cobre sin cortes bajo la antena",
        anchor="start",
        color="var(--blue, #2b5b84)",
    )
    radio = d.box(60.0, 84.0, 150.0, 58.0, "Módulo RF", ["SX1276, salida RFO"], tone=PLAIN)
    matching = d.box(230.0, 84.0, 160.0, 58.0, "Red de adaptación", ["L o π a 868 MHz"], tone=WARM)
    d.arrow(radio.right(), matching.left())
    trace = [
        (390.0, RADIO_Y),
        (430.0, RADIO_Y),
        (430.0, 60.0),
        (450.0, 60.0),
        (450.0, 100.0),
        (470.0, 100.0),
        (470.0, 60.0),
        (490.0, 60.0),
    ]
    d.line(*trace, color="var(--yel, #b8890b)", width=3.0)
    d.label(440.0, 45.0, "antena impresa", color="var(--yel, #b8890b)")
    d.label(
        WIDTH / 2, 352.0, "Vista desde arriba, sin escala: la antena sobresale del plano de masa."
    )
    return d.svg()
