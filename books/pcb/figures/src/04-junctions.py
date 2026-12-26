"""Capítulo 4: cruces y uniones en un esquema (por qué se usan dos T en lugar de una cruz)."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

CAPTION = TextStyle(size=SMALL_SIZE, color=MUTE)
TITLE = TextStyle(weight="600")
ARM = 46
DOT = 4.5


def cross(c: Canvas, cx: float, cy: float, *, dot: bool) -> None:
    c.line([(cx - ARM, cy), (cx + ARM, cy)])
    c.line([(cx, cy - ARM), (cx, cy + ARM)])
    if dot:
        c.circle(cx, cy, DOT, fill=INK)


def tees(c: Canvas, cx: float, cy: float) -> None:
    c.line([(cx - ARM, cy), (cx + ARM, cy)])
    c.line([(cx - 14, cy - ARM), (cx - 14, cy)])
    c.line([(cx + 14, cy), (cx + 14, cy + ARM)])
    c.circle(cx - 14, cy, DOT, fill=INK)
    c.circle(cx + 14, cy, DOT, fill=INK)


def draw() -> str:
    c = Canvas(680, 230)
    columns = [
        (85, "Cruce sin punto", ("no conectados", "(así lo lee KiCad)")),
        (255, "Cruce con punto", ("conectados, pero el", "punto se pierde en", "una mala copia")),
        (425, "Dos uniones en T", ("conectados: una T", "solo se puede leer", "de una forma")),
        (595, "Etiquetas", ("mismo nombre,", "misma red, sin un", "cable que las una")),
    ]
    for x, title, lines in columns:
        c.text(x, 22, title, TITLE)
        for k, line in enumerate(lines):
            c.text(x, 172 + 18 * k, line, CAPTION)
    cross(c, 85, 98, dot=False)
    cross(c, 255, 98, dot=True)
    tees(c, 425, 98)
    for y in (70, 126):
        c.line([(550, y), (590, y)])
        c.text(597, y, "SDA", TextStyle(anchor="start", color=BLUE, mono=True))
    return c.render()
