"""Capítulo 17: los tres niveles detrás de un descriptor (descriptor, fichero abierto e inodo)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE, WARM

FD_X = 10
FD_W = 90
FD_ROW = 36
FD_TOP = 74
FILE_X = 210
FILE_W = 200
FILE_H = 62
INODE_X = 480
INODE_W = 150


def headings(d: BlockDiagram) -> None:
    columns = [
        (FD_X, ["Proceso A:", "descriptores"]),
        (FILE_X, ["Ficheros abiertos", "(tabla del sistema)"]),
        (INODE_X, ["Inodos", "(uno por fichero)"]),
    ]
    for x, lines in columns:
        for row, line in enumerate(lines):
            d.label(x, 16 + row * 18, line, anchor="start", weight="700" if row == 0 else "normal",
                    size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    d = BlockDiagram(INODE_X + INODE_W + 10, 260)
    headings(d)
    rows: dict[int, float] = {}
    for index, fd in enumerate((3, 4, 5)):
        y = FD_TOP + index * FD_ROW
        d.canvas.rect(FD_X, y, FD_W, FD_ROW, tone=ACCENT, radius=0)
        d.label(FD_X + 22, y + FD_ROW / 2, str(fd), mono=True, size=14, color=BLUE, weight="700")
        d.line((FD_X + 44, y), (FD_X + 44, y + FD_ROW), color=BLUE)
        d.canvas.circle(FD_X + 67, y + FD_ROW / 2, 3.5, fill=BLUE)
        rows[fd] = y + FD_ROW / 2
    shared = d.box(FILE_X, 60, FILE_W, FILE_H, "posición: 5", ["flags: O_RDONLY"], mono=True)
    alone = d.box(FILE_X, 172, FILE_W, FILE_H, "posición: 0", ["flags: O_RDONLY"], mono=True)
    start = FD_X + 67
    d.arrow((start, rows[3]), (FILE_X, rows[3]), color=BLUE)
    d.arrow((start, rows[5]), (FILE_X - 40, rows[5]), (FILE_X - 40, shared.left(0.8)[1]),
            shared.left(0.8), color=BLUE)
    d.label(FILE_X - 34, rows[5] - 12, "dup de 3", anchor="start", color=BLUE)
    d.arrow((start, rows[4]), (FILE_X - 70, rows[4]), (FILE_X - 70, alone.left()[1]),
            alone.left(), color=BLUE)
    inode = d.box(INODE_X, 106, INODE_W, 82, "inodo 141967", ["tamaño, dueño,", "bloques…"],
                  tone=WARM)
    d.arrow(shared.right(), (INODE_X - 30, shared.right()[1]), inode.left(0.3), color=BLUE)
    d.arrow(alone.right(), (INODE_X - 30, alone.right()[1]), inode.left(0.7), color=BLUE)
    return d.svg()
