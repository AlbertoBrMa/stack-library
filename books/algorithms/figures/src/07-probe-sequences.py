"""Capítulo 7: el orden de sondeo lineal, cuadrático y doble desde la misma casilla inicial."""

from figures.dsa import CELL_H, array_row
from figures.style import ACCENT, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

M = 16
CELL = 34
LEFT = 24
START = 3
STEP = 5                                    # paso del doble hash
OCCUPIED = {3, 4, 5, 6, 8, 13}
ROW_GAP = 96


def probes(kind: str) -> list[int]:
    """Casillas probadas hasta la primera libre."""
    seq = []
    for i in range(M):
        if kind == "lineal":
            pos = (START + i) % M
        elif kind == "cuadrático":
            pos = (START + i * (i + 1) // 2) % M
        else:
            pos = (START + i * STEP) % M
        seq.append(pos)
        if pos not in OCCUPIED:
            return seq
    return seq


def draw() -> str:
    c = Canvas(600, 50 + 2 * ROW_GAP + CELL_H + 44)
    rows = [("lineal", "lineal (+1, +1, +1…)"),
            ("cuadrático", "cuadrático (+1, +2, +3…)"),
            ("doble", "doble hash (+5, +5, +5…)")]
    for r, (kind, title) in enumerate(rows):
        y = 50 + r * ROW_GAP
        seq = probes(kind)
        values = [""] * M
        for order, pos in enumerate(seq, start=1):
            values[pos] = str(order)
        tones: dict[int, Tone] = {i: WARM for i in OCCUPIED}
        tones[seq[-1]] = ACCENT
        c.text(LEFT, y - 32, f"{title}: prueba {', '.join(map(str, seq))}",
               TextStyle(size=SMALL_SIZE, anchor="start"))
        array_row(c, LEFT, y, values, cell_w=CELL, tones=tones)
    legend = "amarillo: ocupada · azul: donde se queda · número: orden del sondeo"
    c.text(LEFT, 50 + 2 * ROW_GAP + CELL_H + 26, legend, TextStyle(size=SMALL_SIZE, anchor="start"))
    return c.render()
