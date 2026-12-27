"""Capítulo 16: un árbol LSM, de la memtable a los niveles del disco."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTED, PLAIN, WARM

W = 640


def draw() -> str:
    d = BlockDiagram(W, 430)
    d.label(20, 20, "memoria", anchor="start")
    mem = d.box(20, 34, 260, 58, "memtable", ["ordenada; recibe las escrituras"], tone=ACCENT)
    d.label(360, 20, "disco", anchor="start")
    log = d.box(360, 34, 260, 58, "log de solo añadir", ["copia de cada escritura"], tone=WARM)
    d.arrow((150, 8), mem.top())
    d.label(158, 8, "escrituras", anchor="start")
    d.arrow(mem.right(), log.left())
    rows = [("en disco, nivel 0: SSTables recién volcadas, rangos que se solapan", 3, 150, 86),
            ("nivel 1: rangos disjuntos", 4, 250, 120),
            ("nivel 2: unas 10 veces mayor", 6, 350, 92)]
    prev_bottom = mem.bottom()
    for k, (title, count, y, w) in enumerate(rows):
        d.label(20, y - 14, title, anchor="start")
        gap = 8 if k else 12
        for i in range(count):
            d.box(20 + i * (w + gap), y, w, 38, "SSTable", tone=PLAIN if k else MUTED)
        d.arrow(prev_bottom, (150, y - 24))
        d.label(158, (prev_bottom[1] + y - 24) / 2, "volcar" if k == 0 else "compactar",
                anchor="start", color=BLUE)
        prev_bottom = (150, y + 38)
    d.label(W - 20, 410, "una lectura mira la memtable y luego los niveles, de arriba abajo",
            anchor="end", color=BLUE)
    return d.svg()
