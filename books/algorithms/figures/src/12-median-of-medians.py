"""Capítulo 12: la mediana de medianas; 35 valores en 7 grupos de 5, ordenados por su mediana."""

from figures.style import ACCENT, MUTE, PLAIN, SMALL_SIZE, SOLID, WARM, Tone
from figures.svg import Canvas, TextStyle

GROUPS = 7
SIZE = 5
CELL = 40
LEFT = 120
TOP = 40
MID = SIZE // 2
PIVOT_COL = GROUPS // 2


# 35 valores distintos entre 10 y 99, en el orden en que llegan.
VALUES = [
    17, 30, 35, 36, 53, 11, 28, 54, 57, 58, 13, 15, 62, 63, 91, 39, 45, 68, 71, 86,
    19, 61, 73, 75, 78, 44, 70, 77, 94, 95, 10, 66, 81, 90, 93,
]


def columns() -> list[list[int]]:
    """Grupos de 5 ordenados de arriba abajo, y las columnas ordenadas por su mediana."""
    groups = [sorted(VALUES[k:k + SIZE]) for k in range(0, len(VALUES), SIZE)]
    return sorted(groups, key=lambda g: g[MID])


def tone(col: int, row: int) -> Tone:
    if col == PIVOT_COL and row == MID:
        return SOLID
    if col <= PIVOT_COL and row <= MID:
        return ACCENT
    if col >= PIVOT_COL and row >= MID:
        return WARM
    return PLAIN


def draw() -> str:
    cols = columns()
    c = Canvas(LEFT + GROUPS * CELL + 150, TOP + SIZE * CELL + 50)
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    for col, group in enumerate(cols):
        x = LEFT + col * CELL
        c.text(x + CELL / 2, TOP - 14, f"g{col + 1}", small)
        for row, value in enumerate(group):
            t = tone(col, row)
            c.rect(x, TOP + row * CELL, CELL, CELL, tone=t, radius=0)
            c.text(x + CELL / 2, TOP + row * CELL + CELL / 2, str(value),
                   TextStyle(mono=True, color=t.text))
    y_mid = TOP + MID * CELL + CELL / 2
    c.text(LEFT - 10, y_mid, "medianas →", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    right = LEFT + GROUPS * CELL + 10
    start = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    c.text(right, TOP + CELL / 2, "azul: ≤ pivote", start)
    c.text(right, TOP + SIZE * CELL - CELL / 2, "amarillo: ≥ pivote", start)
    c.text(right, y_mid, f"pivote: {cols[PIVOT_COL][MID]}", start)
    c.text(LEFT + GROUPS * CELL / 2, TOP + SIZE * CELL + 24,
           "cada grupo, ordenado de arriba (menor) abajo (mayor)", small)
    return c.render()
