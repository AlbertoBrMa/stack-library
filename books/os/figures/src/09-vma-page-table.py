"""Capítulo 9: las dos capas, las VMA (lo permitido) y la tabla de páginas (lo que está en RAM)."""

from figures.style import ACCENT, BLUE, MUTE, MUTED, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

LABEL_W = 150
X = LABEL_W + 10
CELL = 22
VMA_Y = 30
VMA_H = 52
TABLE_Y = 118

# (nombre, detalle, casillas, páginas presentes, tono); sin tono, un hueco sin VMA.
AREAS: list[tuple[str, str, int, set[int], Tone | None]] = [
    ("código", "r-x, fichero", 5, {0, 1, 3}, ACCENT),
    ("heap", "rw-, anónima", 7, {0, 1}, WARM),
    ("sin VMA", "", 3, set(), None),
    ("pila", "rw-, anónima", 5, {4}, WARM),
]
LEGEND = [
    "con flecha: entrada presente, con su marco en RAM",
    "discontinua: sin entrada (al tocarla, fallo de página)",
]


def draw() -> str:
    width = X + sum(a[2] for a in AREAS) * CELL
    canvas = Canvas(width + 10, TABLE_Y + CELL + 66)
    side = TextStyle(anchor="start", weight="700")
    side_note = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    canvas.text(10, VMA_Y + VMA_H / 2 - 9, "VMA", side)
    canvas.text(10, VMA_Y + VMA_H / 2 + 9, "lo que puede usar", side_note)
    canvas.text(10, TABLE_Y + CELL / 2 - 9, "Tabla de páginas", side)
    canvas.text(10, TABLE_Y + CELL / 2 + 9, "lo que ya está en RAM", side_note)
    canvas.text(X, 12, "direcciones virtuales →", TextStyle(anchor="start", size=SMALL_SIZE,
                                                              color=MUTE))
    x: float = X
    for name, detail, cells, present, tone in AREAS:
        w = cells * CELL
        if tone is None:
            canvas.rect(x, VMA_Y, w, VMA_H, tone=MUTED, radius=0, dashed=True)
            canvas.text(x + w / 2, VMA_Y + VMA_H / 2, name, TextStyle(size=SMALL_SIZE, color=MUTE))
            x += w
            continue
        canvas.rect(x, VMA_Y, w, VMA_H, tone=tone, radius=0)
        canvas.text(x + w / 2, VMA_Y + VMA_H / 2 - 8, name)
        canvas.text(x + w / 2, VMA_Y + VMA_H / 2 + 10, detail,
                    TextStyle(size=SMALL_SIZE, color=MUTE))
        for index in range(cells):
            cell_x = x + index * CELL
            filled = index in present
            canvas.rect(cell_x, TABLE_Y, CELL, CELL, tone=ACCENT if filled else PLAIN,
                        radius=0, dashed=not filled)
            if filled:
                canvas.arrow([(cell_x + CELL / 2, TABLE_Y + CELL),
                              (cell_x + CELL / 2, TABLE_Y + CELL + 24)], color=BLUE)
        x += w
    legend = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    legend_y = TABLE_Y + CELL + 42
    for row, line in enumerate(LEGEND):
        canvas.text(X, legend_y + row * 17, line, legend)
    return canvas.render()
