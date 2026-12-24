"""Capítulo 14: la tabla de páginas de cuatro niveles de x86-64 (48 bits de dirección)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, PLAIN, WARM

BIT = 11
LEFT = 84
FIELD_Y = 30
FIELD_H = 40
TABLE_Y = 128
TABLE_H = 50
TABLE_W = 70
# Nombre y bits de cada campo, del bit 47 al 0.
FIELDS = (("PML4", 9), ("PDPT", 9), ("PD", 9), ("PT", 9), ("despl.", 12))


def draw() -> str:
    width = LEFT + 48 * BIT + 10
    d = BlockDiagram(width, TABLE_Y + TABLE_H + 34)
    bit = 47
    x = float(LEFT)
    centres = []
    for name, bits in FIELDS:
        w = bits * BIT
        tone = WARM if name == "despl." else ACCENT
        d.box(x, FIELD_Y, w, FIELD_H, name, [f"{bits} bits"], tone=tone, mono=True)
        d.label(x + 10, FIELD_Y - 10, str(bit), mono=True)
        d.label(x + w - 10, FIELD_Y - 10, str(bit - bits + 1), mono=True)
        centres.append(x + w / 2)
        bit -= bits
        x += w
    cr3 = d.box(6, TABLE_Y, 56, TABLE_H, "CR3", ["registro"], tone=PLAIN, mono=True)
    previous = cr3.right()
    for index, ((name, _), centre) in enumerate(zip(FIELDS, centres, strict=True)):
        last = name == "despl."
        w = 100 if last else TABLE_W
        title, detail = ("marco", "+ despl.") if last else (name, f"nivel {index + 1}")
        table = d.box(
            centre - w / 2, TABLE_Y, w, TABLE_H, title, [detail], tone=WARM if last else PLAIN
        )
        d.arrow((centre, FIELD_Y + FIELD_H), table.top(), color=MUTE)
        d.arrow(previous, table.left(), color=BLUE)
        previous = table.right()
    note = "cada índice elige una entrada de su tabla, que apunta a la tabla siguiente"
    d.label(width / 2, TABLE_Y + TABLE_H + 20, note)
    return d.svg()
