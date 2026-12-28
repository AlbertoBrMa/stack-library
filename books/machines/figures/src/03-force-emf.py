"""Capítulo 3: F = B·I·l en un conductor y e = B·l·v en una barra que se mueve sobre dos raíles."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, Tone
from figures.svg import Canvas, TextStyle

FIELD = Tone(BLUE_BG, BLUE_BG)


def _field(c: Canvas, x: float, y: float, w: float, h: float) -> None:
    """Zona con B saliendo del papel: puntos en una rejilla."""
    c.rect(x, y, w, h, tone=FIELD, radius=4)
    step = 30
    for i in range(int(w // step)):
        for j in range(int(h // step)):
            cx, cy = x + step / 2 + i * step, y + step / 2 + j * step
            c.circle(cx, cy, 5, fill="none", stroke=BLUE)
            c.circle(cx, cy, 1.5, fill=BLUE)


def _tag(c: Canvas, x: float, y: float, text: str, color: str, anchor: str = "start") -> None:
    """Rótulo con un fondo que tapa los puntos del campo."""
    w = len(text) * 8.5 + 8
    left = x - 4 if anchor == "start" else x - w + 4
    c.backdrop(left, y - 11, w, 22, radius=3)
    c.text(x, y, text, TextStyle(anchor=anchor, color=color))


def draw() -> str:
    c = Canvas(640, 520)
    label = TextStyle(anchor="start")
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    # Arriba: conductor fijo con corriente.
    _field(c, 60, 30, 300, 180)
    c.line([(210, 10), (210, 230)], width=4)
    c.arrow([(225, 170), (225, 80)], color=INK)
    _tag(c, 236, 98, "I", INK)
    c.arrow([(210, 120), (300, 120)], color=YEL, width=3)
    _tag(c, 270, 150, "F = B·I·l", YEL)
    c.text(380, 60, "B sale del papel", label)
    c.text(380, 84, "l: longitud dentro del campo", small)
    c.text(380, 104, "la fuerza es perpendicular", small)
    c.text(380, 122, "al cable y al campo", small)
    # Abajo: raíles, resistencia y barra que se desliza.
    top, bot = 300.0, 480.0
    _field(c, 60, top - 10, 300, bot - top + 20)
    c.line([(40, top), (380, top)], width=3)
    c.line([(40, bot), (380, bot)], width=3)
    c.line([(40, top), (40, 360)])
    c.rect(32, 360, 16, 60, tone=Tone("none", INK), radius=2)
    c.line([(40, 420), (40, bot)])
    c.text(20, 390, "R", TextStyle(anchor="end"))
    c.line([(250, top - 8), (250, bot + 8)], width=6)
    c.arrow([(262, 370), (330, 370)], color=INK)
    _tag(c, 300, 395, "v", INK)
    c.arrow([(240, 340), (240, 420)], color=BLUE)
    _tag(c, 230, 380, "i", BLUE, "end")
    c.arrow([(250, 450), (180, 450)], color=YEL, width=3)
    _tag(c, 175, 450, "F frena", YEL, "end")
    c.text(400, 340, "e = B·l·v", label)
    c.text(400, 364, "la barra empujada genera tensión;", small)
    c.text(400, 382, "su corriente crea una fuerza", small)
    c.text(400, 400, "que se opone al movimiento (Lenz)", small)
    return c.render()
