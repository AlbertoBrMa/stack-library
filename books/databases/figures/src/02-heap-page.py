"""Capítulo 2: una página de 8 KiB, con la cabecera, los punteros de línea y las tuplas."""

from figures.style import ACCENT, BLUE, MUTE, MUTED, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

X = 20
TOP = 46
HEIGHT = 56

# (texto, ancho, tono, desplazamiento de su borde izquierdo en la página)
PARTS: list[tuple[str, float, Tone, str]] = [
    ("cabecera", 84, MUTED, "0"),
    ("lp1", 40, ACCENT, "24"),
    ("lp2", 40, ACCENT, ""),
    ("lp3", 40, ACCENT, ""),
    ("espacio libre", 146, PLAIN, "pd_lower = 36"),
    ("tupla 3", 80, WARM, "pd_upper = 8056"),
    ("tupla 2", 80, WARM, "8104"),
    ("tupla 1", 80, WARM, "8144"),
]


def draw() -> str:
    width = X + sum(p[1] for p in PARTS)
    canvas = Canvas(width + X, TOP + HEIGHT + 84)
    offset = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True)
    centres: list[float] = []
    x: float = X
    for name, w, tone, start in PARTS:
        canvas.rect(x, TOP, w, HEIGHT, tone=tone, radius=0)
        name_y = TOP + HEIGHT / 2 - (8 if tone is PLAIN else 0)
        canvas.text(x + w / 2, name_y, name, TextStyle(mono=name.startswith("lp")))
        if start:
            canvas.line([(x, TOP - 8), (x, TOP)], color=MUTE)
            emphasis = TextStyle(size=SMALL_SIZE, color=BLUE, mono=True, weight="600")
            canvas.text(x, TOP - 20, start, emphasis if start.startswith("pd_") else offset)
        centres.append(x + w / 2)
        x += w
    canvas.line([(x, TOP - 8), (x, TOP)], color=MUTE)
    canvas.text(x, TOP - 20, "8192", offset)
    free_left, free_right = X + 84 + 120, X + 84 + 120 + 146
    mid = TOP + HEIGHT / 2
    canvas.arrow([(free_left + 8, mid + 14), (free_left + 34, mid + 14)], color=MUTE)
    canvas.arrow([(free_right - 8, mid + 14), (free_right - 34, mid + 14)], color=MUTE)
    bottom = TOP + HEIGHT
    for depth, (pointer, tuple_) in enumerate([(3, 5), (2, 6), (1, 7)]):
        y = bottom + 16 + depth * 16
        points = [(centres[pointer], bottom), (centres[pointer], y), (centres[tuple_], y),
                  (centres[tuple_], bottom + 2)]
        canvas.arrow(points, color=BLUE)
    note = TextStyle(size=SMALL_SIZE, color=MUTE)
    canvas.text(width / 2 + X / 2, bottom + 66, "cada puntero de línea apunta a su tupla", note)
    return canvas.render()
