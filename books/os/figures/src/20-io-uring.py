"""Capítulo 20: las dos colas de io_uring, compartidas entre el programa y el kernel."""

from figures.blocks import BlockDiagram, Box
from figures.style import ACCENT, BLUE, INK, MUTE, MUTED, PLAIN, SMALL_SIZE, WARM, Tone

LEFT_W = 170
GAP = 260
CELL = 40
CELLS = 4
SQ_Y = 76
CQ_Y = 150


def queue(d: BlockDiagram, x: float, y: float, entry: str, filled: int) -> None:
    """Fila de casillas; las `filled` primeras llevan una entrada."""
    for index in range(CELLS):
        tone = ACCENT if index < filled else PLAIN
        d.canvas.rect(x + index * CELL, y, CELL, CELL, tone=tone, radius=0)
        if index < filled:
            d.label(x + index * CELL + CELL / 2, y + CELL / 2, entry, mono=True, color=BLUE,
                    size=SMALL_SIZE, weight="700")


def side(
    d: BlockDiagram, x: float, title: str, sq_lines: list[str], cq_lines: list[str], tone: Tone,
) -> Box:
    """Caja de un extremo, con lo que hace a la altura de cada cola."""
    d.canvas.rect(x, 40, LEFT_W, 170, tone=tone)
    d.label(x + LEFT_W / 2, 62, title, color=INK, weight="700", size=14)
    for lines, mid in ((sq_lines, SQ_Y + CELL / 2), (cq_lines, CQ_Y + CELL / 2)):
        for row, line in enumerate(lines):
            d.label(x + LEFT_W / 2, mid + (row - (len(lines) - 1) / 2) * 17, line, size=14,
                    color=INK)
    return Box(x, 40, LEFT_W, 170)


def draw() -> str:
    width = 2 * LEFT_W + GAP + 20
    d = BlockDiagram(width, 236)
    kernel_x = 10 + LEFT_W + GAP
    program = side(d, 10, "Tu programa", ["escribe SQE", "(leer, …)"], ["lee CQE"], PLAIN)
    kernel = side(d, kernel_x, "Kernel", ["ejecuta las", "operaciones"], ["deja el", "resultado"],
                  WARM)
    shared = d.canvas
    group_x = program.x + LEFT_W + 24
    shared.rect(group_x, 18, GAP - 48, 210, tone=MUTED, dashed=True)
    d.label(group_x + (GAP - 48) / 2, 32, "memoria compartida", color=MUTE)
    cells_x = group_x + (GAP - 48 - CELLS * CELL) / 2
    queue(d, cells_x, SQ_Y, "SQE", 3)
    queue(d, cells_x, CQ_Y, "CQE", 2)
    end = cells_x + CELLS * CELL
    sq_mid, cq_mid = SQ_Y + CELL / 2, CQ_Y + CELL / 2
    d.arrow((program.x + LEFT_W, sq_mid), (cells_x - 2, sq_mid), color=BLUE)
    d.arrow((end, sq_mid), (kernel.x, sq_mid), color=BLUE)
    d.arrow((kernel.x, cq_mid), (end + 2, cq_mid), color=BLUE)
    d.arrow((cells_x, cq_mid), (program.x + LEFT_W, cq_mid), color=BLUE)
    centre = cells_x + CELLS * CELL / 2
    d.label(centre, SQ_Y + CELL + 13, "cola de envío (SQ)", color=BLUE, weight="600")
    d.label(centre, CQ_Y + CELL + 13, "cola de terminación (CQ)", color=BLUE, weight="600")
    return d.svg()
