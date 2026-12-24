"""Capítulo 12: una región del malloc de juguete, con sus bloques y la lista de libres."""

from figures.style import ACCENT, BLUE, MUTE, MUTED, PLAIN, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

X = 20
TOP = 104
HEIGHT = 56
LIST_Y = 76

# (nombre, detalle, ancho, tono)
BLOCKS: list[tuple[str, str, float, Tone]] = [
    ("cab", "16", 46, MUTED),
    ("datos", "ocupado", 96, ACCENT),
    ("cab", "16", 46, MUTED),
    ("libre", "", 66, PLAIN),
    ("cab", "16", 46, MUTED),
    ("libre", "", 210, PLAIN),
    ("fin", "16", 46, MUTED),
]


def draw() -> str:
    width = X + sum(b[2] for b in BLOCKS)
    canvas = Canvas(width + X, TOP + HEIGHT + 58)
    title = TextStyle(anchor="start", weight="700")
    canvas.text(X, 16, "región (1 MiB, de mmap)", title)
    x: float = X
    starts: list[float] = []
    for name, detail, w, tone in BLOCKS:
        starts.append(x)
        canvas.rect(x, TOP, w, HEIGHT, tone=tone, radius=0)
        mid = TOP + HEIGHT / 2
        name_style = TextStyle(color=tone.text, mono=name == "cab" or name == "fin")
        canvas.text(x + w / 2, mid - 8 if detail else mid, name, name_style)
        if detail:
            canvas.text(x + w / 2, mid + 11, detail, TextStyle(size=SMALL_SIZE, color=MUTE))
        x += w
    free = [starts[i] + BLOCKS[i][2] / 2 for i in (3, 5)]
    canvas.arrow(
        [(free[0], TOP - 3), (free[0], LIST_Y), (free[1], LIST_Y), (free[1], TOP - 3)],
        color=BLUE, start=True,
    )
    label = TextStyle(color=BLUE, weight="600", size=SMALL_SIZE)
    centre = (free[0] + free[1]) / 2
    canvas.text(centre, LIST_Y - 32, "lista de libres", label)
    note = TextStyle(size=SMALL_SIZE, color=MUTE)
    canvas.text(centre, LIST_Y - 14, "(enlaces dentro de los propios bloques libres)", note)
    data_x = starts[1]
    bottom = TOP + HEIGHT
    canvas.arrow([(data_x, bottom + 40), (data_x, bottom + 3)], color=BLUE)
    start_label = TextStyle(color=BLUE, weight="600", size=SMALL_SIZE, anchor="start")
    canvas.text(data_x + 8, bottom + 34, "mi_malloc devuelve esto", start_label)
    return canvas.render()
