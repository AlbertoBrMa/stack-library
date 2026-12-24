"""Capítulo 8: la ruta de datos de LOAD R2, [20] (la dirección sale y el dato vuelve)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, INK, PLAIN, WARM

LEFT_X = 20
BOX_W = 150
MEM_X = 400
ADDRESS_Y = 72
DATA_Y = 152


def draw() -> str:
    d = BlockDiagram(580, 206)
    d.group(LEFT_X - 10, 10, 210, 186, "CPU", tone=ACCENT)
    inst = d.box(
        LEFT_X, ADDRESS_Y - 22, BOX_W, 44, "instrucción", ["LOAD R2, [20]: inm = 20"], tone=PLAIN
    )
    regs = d.box(
        LEFT_X, DATA_Y - 22, BOX_W, 44, "R2", ["registro de destino"], tone=PLAIN, mono=True
    )
    memory = d.box(
        MEM_X, ADDRESS_Y - 22, 160, DATA_Y - ADDRESS_Y + 44, "memoria", ["mem[20]"], tone=WARM
    )
    d.arrow(inst.right(), (memory.x, ADDRESS_Y), color=BLUE)
    d.label(
        (inst.x + inst.w + memory.x) / 2 + 20, ADDRESS_Y - 12, "bus de direcciones: 20", color=INK
    )
    d.arrow((memory.x, DATA_Y), regs.right(), color=BLUE)
    d.label((regs.x + regs.w + memory.x) / 2 + 20, DATA_Y - 12, "bus de datos: mem[20]", color=INK)
    return d.svg()
