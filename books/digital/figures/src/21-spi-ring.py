"""Capítulo 21: los registros de desplazamiento del maestro y del esclavo SPI, unidos en anillo."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, FONT_SIZE, MUTE, PLAIN, WARM
from figures.svg import TextStyle

WIDTH = 640
CELL = 26
CELL_H = 30
REG_Y = 104
MASTER_REG_X = 68
SLAVE_REG_X = 376
LINE_Y = 70
SCK_Y = 196
SS_Y = 240
GAP_MID = 320


def register(d: BlockDiagram, x: float) -> None:
    """Ocho casillas con los bits 7 a 0; el bit 7 a la izquierda (sale primero)."""
    for i in range(8):
        d.canvas.rect(x + i * CELL, REG_Y, CELL, CELL_H, tone=PLAIN, radius=0)
        d.canvas.text(x + i * CELL + CELL / 2, REG_Y + CELL_H / 2, str(7 - i), TextStyle(mono=True))
    d.arrow((x + 8 * CELL - 30, REG_Y + CELL_H + 16), (x + 30, REG_Y + CELL_H + 16), color=MUTE)
    d.label(x + 4 * CELL, REG_Y + CELL_H + 32, "desplaza un bit por pulso")


def draw() -> str:
    d = BlockDiagram(WIDTH, 276)
    d.group(8, 8, 284, 260, "MAESTRO (ATmega328P)", tone=ACCENT)
    d.group(348, 8, 284, 260, "ESCLAVO", tone=WARM)
    register(d, MASTER_REG_X)
    register(d, SLAVE_REG_X)
    master_bit7 = MASTER_REG_X + CELL / 2
    slave_bit0 = SLAVE_REG_X + 7.5 * CELL
    d.arrow((master_bit7, REG_Y), (master_bit7, LINE_Y), (slave_bit0, LINE_Y), (slave_bit0, REG_Y))
    d.label(GAP_MID, LINE_Y - 12, "MOSI", color=MUTE, size=FONT_SIZE, mono=True)
    miso_y = REG_Y + CELL_H / 2
    d.arrow((SLAVE_REG_X, miso_y), (MASTER_REG_X + 8 * CELL, miso_y))
    d.label(GAP_MID, miso_y - 12, "MISO", color=MUTE, size=FONT_SIZE, mono=True)
    for y, source, target in (
        (SCK_Y, "generador de reloj", "SCK"),
        (SS_Y, "un pin cualquiera", "SS (activa a nivel bajo)"),
    ):
        d.label(28, y, source, anchor="start", color=MUTE, size=FONT_SIZE)
        d.arrow((200, y), (368, y))
        d.label(376, y, target, anchor="start", color=MUTE, size=FONT_SIZE)
    return d.svg()
