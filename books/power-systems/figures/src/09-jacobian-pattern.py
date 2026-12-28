"""Capítulo 9: qué casillas del jacobiano de la red de referencia son distintas de cero."""

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

ANGLES = ["N1", "N2", "N3", "N4", "N5", "G3"]       # filas ΔP y columnas θ
MODULES = ["N1", "N2", "N3", "N4", "N5"]            # filas ΔQ y columnas V
BRANCHES = {("N1", "N2"), ("N1", "N3"), ("N2", "N4"), ("N3", "N4"), ("N3", "N5"),
            ("N4", "N5"), ("N3", "G3"), ("N1", "G1")}
CELL = 24
LEFT, TOP = 110, 70


def linked(a: str, b: str) -> bool:
    return a == b or (a, b) in BRANCHES or (b, a) in BRANCHES


def draw() -> str:
    rows = [("ΔP", n) for n in ANGLES] + [("ΔQ", n) for n in MODULES]
    cols = [("θ", n) for n in ANGLES] + [("V", n) for n in MODULES]
    size = len(rows) * CELL
    c = Canvas(LEFT + size + 150, TOP + size + 34)
    head = TextStyle(size=SMALL_SIZE, color=MUTE)
    for j, (var, node) in enumerate(cols):
        x = LEFT + j * CELL + CELL / 2
        c.text(x, TOP - 30, var, head)
        c.text(x, TOP - 14, node, head)
    for i, (eq, node) in enumerate(rows):
        y = TOP + i * CELL + CELL / 2
        c.text(LEFT - 10, y, f"{eq} {node}", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
        for j, (_, other) in enumerate(cols):
            full = linked(node, other)
            tone = Tone(BLUE, BLUE) if full else Tone(BG, MUTE)
            c.rect(LEFT + j * CELL + 2, TOP + i * CELL + 2, CELL - 4, CELL - 4,
                   tone=tone, radius=2, width=0.6)
    split = 6 * CELL
    c.line([(LEFT + split, TOP - 4), (LEFT + split, TOP + size + 4)], color=INK, width=2)
    c.line([(LEFT - 4, TOP + split), (LEFT + size + 4, TOP + split)], color=INK, width=2)
    note = TextStyle(size=SMALL_SIZE, color=INK, anchor="start")
    right = LEFT + size + 14
    c.text(right, TOP + split / 2 - 9, "H = ∂P/∂θ (izq.)", note)
    c.text(right, TOP + split / 2 + 9, "N = ∂P/∂V (dcha.)", note)
    c.text(right, TOP + split + (size - split) / 2 - 9, "M = ∂Q/∂θ (izq.)", note)
    c.text(right, TOP + split + (size - split) / 2 + 9, "L = ∂Q/∂V (dcha.)", note)
    legend_y = TOP + size + 18
    c.rect(LEFT, legend_y - 7, 14, 14, tone=Tone(BLUE, BLUE), radius=2, width=0)
    c.text(LEFT + 20, legend_y, "distinta de cero", note)
    c.rect(LEFT + 140, legend_y - 7, 14, 14, tone=Tone(BG, MUTE), radius=2, width=0.6)
    c.text(LEFT + 160, legend_y, "cero", note)
    return c.render()
