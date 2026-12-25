"""Capítulo 27: distancia de aislamiento (por el aire) y distancia de fuga (por la superficie)."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, WARM, YEL
from figures.svg import Canvas, TextStyle

LEFT, RIGHT = 60, 580  # bordes de la placa
PAD_L, PAD_R = (150, 260), (380, 490)  # pistas del primario y del secundario
SLOT = (305, 335, 30)  # ranura: borde izquierdo, derecho y profundidad
VIEW = 196  # alto de cada vista
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def view(c: Canvas, top: float, title: str, *, slot: bool) -> None:
    surface = top + 104
    c.text(LEFT, top + 14, title, TextStyle(anchor="start", weight="600"))
    if slot:
        x1, x2, depth = SLOT
        outline = (
            f"M {LEFT} {surface} H {x1} V {surface + depth} H {x2} V {surface} H {RIGHT}"
            f" V {surface + 40} H {LEFT} Z"
        )
    else:
        outline = f"M {LEFT} {surface} H {RIGHT} V {surface + 40} H {LEFT} Z"
    c.path(outline, fill=WARM.fill, stroke=WARM.stroke)
    for (x1, x2), name in ((PAD_L, "primario"), (PAD_R, "secundario")):
        c.rect(x1, surface - 10, x2 - x1, 10, radius=1)
        c.text((x1 + x2) / 2, surface - 24, name, TextStyle(size=SMALL_SIZE))
    y_air = surface - 44
    for x in (PAD_L[1], PAD_R[0]):
        c.line([(x, surface - 10), (x, y_air - 6)], color=BLUE, width=THIN, dashed=True)
    c.arrow([(PAD_L[1], y_air), (PAD_R[0], y_air)], color=BLUE, start=True)
    c.text(
        (PAD_L[1] + PAD_R[0]) / 2,
        y_air - 13,
        "aislamiento: por el aire",
        TextStyle(size=SMALL_SIZE, color=BLUE),
    )
    y = surface + 3
    if slot:
        x1, x2, depth = SLOT
        path = [
            (PAD_L[1], y),
            (x1 + 3, y),
            (x1 + 3, y + depth - 6),
            (x2 - 3, y + depth - 6),
            (x2 - 3, y),
            (PAD_R[0], y),
        ]
    else:
        path = [(PAD_L[1], y), (PAD_R[0], y)]
    c.line(path, color=YEL, width=3)
    c.text(
        (PAD_L[1] + PAD_R[0]) / 2,
        surface + 58,
        "fuga: por la superficie",
        TextStyle(size=SMALL_SIZE, color=YEL),
    )
    c.text(RIGHT - 10, surface + 20, "placa", TextStyle(anchor="end", size=SMALL_SIZE, color=INK))


def draw() -> str:
    c = Canvas(RIGHT + 40, 2 * VIEW - 10)
    view(c, 0, "Placa lisa", slot=False)
    view(c, VIEW, "Con una ranura fresada: la fuga se alarga, el aire no cambia", slot=True)
    c.line([(LEFT, VIEW - 8), (RIGHT, VIEW - 8)], color=MUTE, width=THIN)
    return c.render()
