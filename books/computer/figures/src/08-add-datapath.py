"""Capítulo 8: la ruta de datos de ADD R0, R1 (dos registros a la ALU y el resultado a R0)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTED, PLAIN, WARM

REG_X = 44
REG_W = 120
REG_H = 30
REG_TOP = 44
ALU_X = 320
ALU_W = 120
RESULT_Y = 222
# Registros que lee la instrucción ADD R0, R1.
OPERANDS = (0, 1)


def draw() -> str:
    d = BlockDiagram(580, 250)
    d.label(REG_X + REG_W / 2, REG_TOP - 18, "registros", size=14, weight="600")
    rows = {}
    for index in range(4):
        used = index in OPERANDS
        y = REG_TOP + index * REG_H
        rows[index] = d.box(
            REG_X, y, REG_W, REG_H, f"R{index}", tone=ACCENT if used else MUTED, mono=True
        )
    alu = d.box(
        ALU_X, REG_TOP - 10, ALU_W, 4 * REG_H + 20, "ALU", ["operación:", "suma"], tone=WARM
    )
    for index, port in ((0, "A"), (1, "B")):
        port_y = rows[index].center[1]
        d.arrow((REG_X + REG_W, port_y), (ALU_X, port_y), color=BLUE)
        d.label((REG_X + REG_W + ALU_X) / 2, port_y - 10, f"R{index} → entrada {port}", color=BLUE)
    out_x = ALU_X + ALU_W / 2
    d.arrow(
        (out_x, alu.y + alu.h),
        (out_x, RESULT_Y),
        (14, RESULT_Y),
        (14, rows[0].center[1]),
        rows[0].left(),
        color=BLUE,
    )
    d.label((14 + out_x) / 2, RESULT_Y - 12, "resultado: se escribe en R0 en el flanco", color=BLUE)
    flags = d.box(486, alu.center[1] - 26, 80, 52, "Z, N", ["flags"], tone=PLAIN, mono=True)
    d.arrow(alu.right(), flags.left(), color=BLUE)
    return d.svg()
