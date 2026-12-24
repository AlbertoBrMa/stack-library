"""Capítulo 10: las capas de asignadores de un programa Python, de pymalloc al kernel."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, WARM

WIDTH = 600
COL_W = 180
COLS = (10, 210, 410)
BOX_H = 50


def draw() -> str:
    d = BlockDiagram(WIDTH, 350)
    small = d.box(COLS[0], 10, COL_W, BOX_H, "Objetos ≤ 512 bytes", tone=ACCENT)
    large = d.box(COLS[1], 10, COL_W, BOX_H, "Objetos > 512 bytes", tone=ACCENT)
    ext = d.box(COLS[2], 10, COL_W, BOX_H, "Extensiones en C", ["numpy, drivers…"])
    pymalloc = d.box(COLS[0], 100, COL_W, BOX_H, "pymalloc", ["arenas de 1 MiB"], tone=ACCENT)
    glibc_lines = ["tcache, bins, arenas"]
    glibc = d.box(10, 190, WIDTH - 20, BOX_H, "malloc de glibc", glibc_lines)
    kernel = d.box(160, 290, WIDTH - 320, BOX_H, "Kernel", ["capítulo 9"], tone=WARM)
    d.arrow(small.bottom(), pymalloc.top(), color=BLUE)
    d.arrow(pymalloc.bottom(), (pymalloc.bottom()[0], glibc.y), color=BLUE)
    for box in (large, ext):
        d.arrow(box.bottom(), (box.bottom()[0], glibc.y), color=BLUE)
    d.arrow(glibc.bottom(), kernel.top(), color=BLUE)
    d.label(WIDTH / 2 + 12, (glibc.y + glibc.h + kernel.y) / 2, "brk / mmap",
            anchor="start", color=BLUE, mono=True, size=14)
    return d.svg()
