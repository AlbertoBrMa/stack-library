"""Capítulo 14: de dirección virtual a física (cambia la página, no el desplazamiento)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, WARM

LEFT = 20
PAGE_W = 340
OFFSET_W = 180
ROW_H = 50
VIRTUAL_Y = 34
PHYSICAL_Y = 200


def draw() -> str:
    d = BlockDiagram(LEFT * 2 + PAGE_W + OFFSET_W, PHYSICAL_Y + ROW_H + 14)
    for y, title, page in (
        (VIRTUAL_Y, "dirección virtual", "número de página virtual"),
        (PHYSICAL_Y, "dirección física", "número de marco físico"),
    ):
        d.label(LEFT, y - 14, title, anchor="start", color=INK, size=14, weight="600")
        d.box(LEFT, y, PAGE_W, ROW_H, page, tone=ACCENT)
        d.box(LEFT + PAGE_W, y, OFFSET_W, ROW_H, "desplazamiento", ["12 bits (4 KiB)"], tone=WARM)
    page_x = LEFT + PAGE_W / 2
    table = d.box(page_x - 90, 112, 180, 46, "traducción", ["tabla de páginas"], tone=PLAIN)
    d.arrow((page_x, VIRTUAL_Y + ROW_H), table.top(), color=BLUE)
    d.arrow(table.bottom(), (page_x, PHYSICAL_Y), color=BLUE)
    offset_x = LEFT + PAGE_W + OFFSET_W / 2
    d.arrow((offset_x, VIRTUAL_Y + ROW_H), (offset_x, PHYSICAL_Y), color=MUTE)
    d.label(offset_x + 8, (VIRTUAL_Y + ROW_H + PHYSICAL_Y) / 2 - 9, "se copia", anchor="start")
    d.label(offset_x + 8, (VIRTUAL_Y + ROW_H + PHYSICAL_Y) / 2 + 9, "tal cual", anchor="start")
    return d.svg()
