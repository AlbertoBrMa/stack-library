"""Capítulo 5: un pad del SOT-223 frente a la patilla, en la huella de TI y en la de KiCad."""

from figures.pcb_copper import COPPER
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

S = 120  # píxeles por milímetro
X0 = 60  # dónde cae el centro del encapsulado
FOOT = (2.9, 3.65)  # pie en el peor caso: puntas a 7,3/2 y pie de 0,75 mm
ROWS = [
    ("Ejemplo de TI (DCY0004A)", 1.825, 3.975, 70),
    ("KiCad SOT-223-3_TabPin2", 2.15, 4.15, 190),
]
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
LEAD = Tone("var(--mute, #5b626c)", INK)


def x(mm: float) -> float:
    return X0 + mm * S


def dimension(c: Canvas, a: float, b: float, y: float, text: str) -> None:
    c.line([(x(a), y - 5), (x(a), y + 5)], color=BLUE, width=THIN)
    c.line([(x(b), y - 5), (x(b), y + 5)], color=BLUE, width=THIN)
    c.line([(x(a), y), (x(b), y)], color=BLUE, width=THIN)
    c.text((x(a) + x(b)) / 2, y + 14, text, TextStyle(size=SMALL_SIZE, color=BLUE))


def row(c: Canvas, title: str, inner: float, outer: float, top: float) -> None:
    c.text(x(0) + 4, top - 22, title, TextStyle(anchor="start", weight="600"))
    c.rect(x(inner), top, (outer - inner) * S, 34, tone=COPPER, radius=4, width=THIN)
    c.rect(x(FOOT[0]), top + 9, (FOOT[1] - FOOT[0]) * S, 16, tone=LEAD, radius=0, width=THIN)
    dimension(c, inner, FOOT[0], top + 50, f"talón {FOOT[0] - inner:.3f}".replace(".", ","))
    dimension(c, FOOT[1], outer, top + 50, f"puntera {outer - FOOT[1]:.3f}".replace(".", ","))


def draw() -> str:
    c = Canvas(640, 330)
    for title, inner, outer, top in ROWS:
        row(c, title, inner, outer, top)
    axis = 296
    c.line([(x(0), axis), (x(4.6), axis)], color=MUTE, width=THIN)
    for mm in range(5):
        c.line([(x(mm), axis - 4), (x(mm), axis + 4)], color=MUTE, width=THIN)
        c.text(x(mm), axis + 16, f"{mm} mm", SMALL)
    c.line([(x(0), 30), (x(0), axis)], color=MUTE, width=THIN, dashed=True)
    c.text(
        x(0) + 6,
        18,
        "centro del encapsulado",
        TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"),
    )
    for y1, y2 in ((60, 150), (182, axis)):
        c.line([(x(1.85), y1), (x(1.85), y2)], color=MUTE, width=THIN, dashed=True)
    c.text(
        x(1.85) - 4,
        280,
        "borde del cuerpo (máx.)",
        TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"),
    )
    c.rect(x(3.0), 18, 14, 10, tone=LEAD, radius=0, width=THIN)
    c.text(
        x(3.0) + 20,
        23,
        "pie de la patilla, peor caso",
        TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"),
    )
    return c.render()
