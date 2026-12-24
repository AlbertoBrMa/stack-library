"""Capítulo 10: las partes de una URL de conexión de SQLAlchemy."""

from figures.style import ACCENT, BLUE, MUTE, PLAIN, SMALL_SIZE, WARM, Tone, text_width
from figures.svg import Canvas, TextStyle

X = 10
TOP = 10
HEIGHT = 34
BOX_PAD = 8
SEP_PAD = 4

# (texto, etiqueta, tono); sin etiqueta, es un separador.
PIECES: list[tuple[str, str, Tone | None]] = [
    ("postgresql", "dialecto", ACCENT),
    ("+", "", None),
    ("psycopg", "driver", WARM),
    ("://", "", None),
    ("ana:secreto", "usuario y contraseña", PLAIN),
    ("@", "", None),
    ("db.example.com:5432", "host:puerto", PLAIN),
    ("/", "", None),
    ("tienda", "base", PLAIN),
]


def piece_width(text: str, tone: Tone | None) -> float:
    return text_width(text, mono=True) + (2 * BOX_PAD if tone else 2 * SEP_PAD)


def draw() -> str:
    width = 2 * X + sum(piece_width(text, tone) for text, _, tone in PIECES)
    canvas = Canvas(width, TOP + HEIGHT + 52)
    code = TextStyle(mono=True)
    label_style = TextStyle(size=SMALL_SIZE, color=BLUE, weight="600")
    x: float = X
    bottom = TOP + HEIGHT
    for text, label, tone in PIECES:
        w = piece_width(text, tone)
        centre = x + w / 2
        if tone is None:
            canvas.text(centre, TOP + HEIGHT / 2, text, TextStyle(mono=True, color=MUTE))
        else:
            canvas.rect(x, TOP, w, HEIGHT, tone=tone, radius=4)
            canvas.text(centre, TOP + HEIGHT / 2, text, code)
            canvas.line([(x + 3, bottom + 6), (x + 3, bottom + 12), (x + w - 3, bottom + 12),
                         (x + w - 3, bottom + 6)], color=BLUE)
            canvas.text(centre, bottom + 28, label, label_style)
        x += w
    return canvas.render()
