"""Capítulo 8: las piezas de la CPU T16 (PC, registros, ALU, unidad de control) y la memoria."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, INK, PLAIN, WARM

WIDTH = 600
MEMORY_Y = 300


def draw() -> str:
    d = BlockDiagram(WIDTH, MEMORY_Y + 70)
    d.group(16, 10, WIDTH - 32, 232, "CPU", tone=ACCENT)
    pc = d.box(40, 52, 76, 54, "PC", ["contador de", "programa"], mono=True)
    regs = d.box(136, 52, 130, 54, "R0..R3", ["registros"], mono=True)
    alu = d.box(380, 52, 184, 60, "ALU", ["suma, resta, compara", "flags Z, N"], tone=WARM)
    d.arrow(regs.right(0.3), alu.left(0.3 * 54 / 60))
    d.arrow((alu.x, regs.y + 0.75 * regs.h), regs.right(0.75))
    d.label((regs.x + regs.w + alu.x) / 2, regs.y + 6, "operandos")
    d.label((regs.x + regs.w + alu.x) / 2, regs.y + regs.h + 6, "resultado")
    control = d.box(40, 160, 340, 58, "Unidad de control", ["decodifica y genera las señales"])
    d.arrow(pc.bottom(), (pc.bottom()[0], control.y))
    d.arrow(regs.bottom(), (regs.bottom()[0], control.y), both=True)
    d.arrow(
        (alu.x + alu.w / 2, control.y + control.h / 2),
        (control.x + control.w, control.y + control.h / 2),
    )
    d.label(alu.x + alu.w / 2 + 6, control.y + control.h / 2 - 14, "flags", anchor="start")
    d.line((alu.x + alu.w / 2, alu.y + alu.h), (alu.x + alu.w / 2, control.y + control.h / 2))
    d.box(16, MEMORY_Y, WIDTH - 32, 56, "Memoria", ["256 palabras: programa y datos"], tone=PLAIN)
    address_x, data_x = 110, 300
    d.arrow((address_x, control.y + control.h), (address_x, MEMORY_Y))
    d.label(address_x + 8, 270, "direcciones", anchor="start", color=INK)
    d.arrow((data_x, control.y + control.h), (data_x, MEMORY_Y), both=True)
    d.label(data_x + 8, 270, "datos", anchor="start", color=INK)
    return d.svg()
