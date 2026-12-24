"""Capítulo 9: la copia al escribir tras fork, antes y después de que el hijo escriba."""

from collections.abc import Sequence

from figures.blocks import BlockDiagram, Box
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM

PARENT_X = 10
CHILD_X = 450
TABLE_W = 120
FRAME_X = 220
FRAME_W = 150
ROW = 36


def table(d: BlockDiagram, x: float, y: float, name: str, entries: Sequence[str]) -> list[Box]:
    """Tabla de páginas con una fila por entrada (página y permisos)."""
    d.label(x + TABLE_W / 2, y - 12, name, color=MUTE, weight="700")
    rows = []
    for index, entry in enumerate(entries):
        tone = WARM if entry.endswith("rw") else ACCENT
        rows.append(d.box(x, y + index * ROW, TABLE_W, ROW, entry, tone=tone, mono=True))
    return rows


def panel(d: BlockDiagram, top: float, title: str, *, written: bool) -> float:
    """Un momento de la historia; devuelve la altura de su borde inferior."""
    d.label(PARENT_X, top + 10, title, anchor="start", color=INK, weight="700", size=14)
    y = top + 56
    parent = table(d, PARENT_X, y, "tabla del padre", ["pág. A: r-", "pág. B: r-"])
    child_b = "pág. B: rw" if written else "pág. B: r-"
    child = table(d, CHILD_X, y, "tabla del hijo", ["pág. A: r-", child_b])
    names = ["marco 1: A", "marco 2: B"] + (["marco 3: copia de B"] if written else [])
    frames = [
        d.box(FRAME_X, y - 6 + index * (ROW + 10), FRAME_W, ROW, name, tone=PLAIN)
        for index, name in enumerate(names)
    ]
    d.label(FRAME_X + FRAME_W / 2, y - 22, "RAM", color=MUTE, weight="700")
    for row, frame in zip(parent, frames, strict=False):
        d.arrow(row.right(), frame.left(), color=BLUE)
    targets = [frames[0], frames[2] if written else frames[1]]
    for row, frame in zip(child, targets, strict=True):
        d.arrow(row.left(), frame.right(), color=BLUE)
    return frames[-1].y + ROW


def draw() -> str:
    d = BlockDiagram(CHILD_X + TABLE_W + 10, 400)
    first = panel(d, 0, "Justo después de fork: los dos apuntan a los mismos marcos",
                  written=False)
    d.line((PARENT_X, first + 18), (CHILD_X + TABLE_W, first + 18), color=MUTE, width=0.5)
    second = panel(d, first + 30, "Después de que el hijo escribe en B", written=True)
    note = "r- = sin permiso de escritura en la tabla, aunque la VMA diga rw-p"
    d.label(PARENT_X, second + 26, note, anchor="start", size=SMALL_SIZE)
    d.canvas.height = second + 44
    return d.svg()
