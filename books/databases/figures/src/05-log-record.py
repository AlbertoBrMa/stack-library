"""Capítulo 5: el formato de un registro del almacén clave-valor con log."""

from figures.style import ACCENT, BLUE, MUTE, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

X = 20
TOP = 34
HEIGHT = 54

# (nombre, detalle, ancho, tono, longitud variable, desplazamiento del borde izquierdo)
FIELDS: list[tuple[str, str, float, Tone, bool, str]] = [
    ("crc", "4 bytes", 96, WARM, False, "0"),
    ("len_clave", "4 bytes", 112, ACCENT, False, "4"),
    ("len_valor", "4 bytes", 112, ACCENT, False, "8"),
    ("clave", "UTF-8", 136, PLAIN, True, "12"),
    ("valor", "bytes", 136, PLAIN, True, "12 + len_clave"),
]
NOTES = [
    "crc = zlib.crc32(len_clave + len_valor + clave + valor)",
    "len_valor = 0xFFFFFFFF → lápida (borrado), sin bytes de valor",
]


def bracket(canvas: Canvas, x1: float, x2: float, y: float, label: str) -> None:
    """Corchete bajo un tramo de campos, con su etiqueta debajo."""
    canvas.line([(x1 + 2, y - 6), (x1 + 2, y), (x2 - 2, y), (x2 - 2, y - 6)], color=BLUE)
    canvas.text((x1 + x2) / 2, y + 12, label, TextStyle(size=SMALL_SIZE, color=BLUE, weight="600"))


def draw() -> str:
    width = X + sum(f[2] for f in FIELDS)
    canvas = Canvas(width + X, TOP + HEIGHT + 128)
    offset = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="start")
    edges: list[float] = []
    x: float = X
    for name, detail, w, tone, variable, start in FIELDS:
        edges.append(x)
        canvas.rect(x, TOP, w, HEIGHT, tone=tone, radius=0, dashed=variable)
        mid = TOP + HEIGHT / 2
        canvas.text(x + w / 2, mid - 8, name, TextStyle(mono=True))
        canvas.text(x + w / 2, mid + 11, detail, TextStyle(size=SMALL_SIZE, color=MUTE))
        canvas.line([(x, TOP - 8), (x, TOP)], color=MUTE)
        canvas.text(x + 3, TOP - 16, start, offset)
        x += w
    edges.append(x)
    bottom = TOP + HEIGHT
    bracket(canvas, edges[0], edges[3], bottom + 14, "cabecera: 12 bytes")
    bracket(canvas, edges[1], edges[5], bottom + 44, "lo que cubre el crc")
    note = TextStyle(size=SMALL_SIZE, mono=True, anchor="start")
    for row, text in enumerate(NOTES):
        canvas.text(X, bottom + 84 + row * 20, text, note)
    return canvas.render()
