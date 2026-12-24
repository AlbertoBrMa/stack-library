"""Capítulo 15: las cuatro fases de gcc (preprocesador, compilador, ensamblador y enlazador)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, INK, PLAIN, WARM

FILE_X = 20
FILE_W = 92
FILE_H = 36
PITCH = 74
TOP = 10
TEXT_X = FILE_X + FILE_W + 22
WIDTH = 480
# Fichero que sale, qué contiene y la opción de gcc que para justo ahí.
STAGES = (
    ("preprocesador", "hola.i", "C sin #include ni macros", "gcc -E"),
    ("compilador cc1", "hola.s", "ensamblador x86-64", "gcc -S"),
    ("ensamblador as", "hola.o", "código máquina con huecos", "gcc -c"),
    ("enlazador ld", "hola", "ejecutable ELF", "gcc"),
)


def draw() -> str:
    d = BlockDiagram(WIDTH, TOP + len(STAGES) * PITCH + FILE_H + 10)
    d.box(FILE_X, TOP, FILE_W, FILE_H, "hola.c", tone=ACCENT, mono=True)
    d.label(TEXT_X, TOP + FILE_H / 2, "tu código fuente", anchor="start", color=INK, size=14)
    d.label(WIDTH - 16, TOP + FILE_H / 2, "para ahí con", anchor="end")
    for index, (tool, name, content, option) in enumerate(STAGES, start=1):
        y = TOP + index * PITCH
        centre = FILE_X + FILE_W / 2
        d.arrow((centre, y - PITCH + FILE_H), (centre, y), color=BLUE)
        d.label(
            centre + 12, y - (PITCH - FILE_H) / 2, tool, anchor="start", color=BLUE, weight="600"
        )
        tone = WARM if index == len(STAGES) else PLAIN
        d.box(FILE_X, y, FILE_W, FILE_H, name, tone=tone, mono=True)
        d.label(TEXT_X, y + FILE_H / 2, content, anchor="start", color=INK, size=14)
        d.label(WIDTH - 16, y + FILE_H / 2, option, anchor="end", color=INK, mono=True, size=14)
    return d.svg()
