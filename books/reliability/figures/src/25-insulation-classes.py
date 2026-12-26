"""Capítulo 25: las clases I, II y III de protección frente al choque eléctrico."""

from figures.style import ACCENT, INK, MUTE, MUTED, PLAIN, SMALL_SIZE, SOLID, WARM, Tone
from figures.svg import Canvas, TextStyle

NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)
TITLE = TextStyle(weight="600")
SMALL = TextStyle(size=SMALL_SIZE)


def doble_cuadrado(c: Canvas, x: float, y: float) -> None:
    c.rect(x, y, 22, 22, tone=PLAIN, radius=0)
    c.rect(x + 6, y + 6, 10, 10, tone=PLAIN, radius=0)


def tierra(c: Canvas, x: float, y: float) -> None:
    c.line([(x, y), (x, y + 14)])
    for k, half in enumerate((12.0, 8.0, 4.0)):
        c.line([(x - half, y + 14 + 5 * k), (x + half, y + 14 + 5 * k)])


def clase_i(c: Canvas, x: float) -> None:
    c.text(x + 100, 24, "Clase I", TITLE)
    c.rect(x + 20, 50, 160, 130, tone=WARM, width=3)
    c.rect(x + 40, 70, 120, 90, tone=ACCENT)
    c.rect(x + 65, 95, 70, 40, tone=SOLID)
    c.text(x + 100, 115, "activas", TextStyle(size=SMALL_SIZE, color="var(--bg, #faf8f4)"))
    c.text(x + 100, 82, "aislamiento básico", SMALL)
    c.text(x + 100, 194, "carcasa metálica", NOTE)
    c.line([(x + 180, 160), (x + 196, 160), (x + 196, 210)], color=INK)
    tierra(c, x + 196, 210)
    c.text(x + 100, 255, "tierra de protección:", NOTE)
    c.text(x + 100, 271, "si el aislamiento falla, salta", NOTE)
    c.text(x + 100, 287, "el diferencial", NOTE)


def clase_ii(c: Canvas, x: float) -> None:
    c.text(x + 100, 24, "Clase II", TITLE)
    c.rect(x + 20, 50, 160, 130, tone=MUTED)
    c.rect(x + 30, 60, 140, 110, tone=ACCENT)
    c.rect(x + 45, 75, 110, 80, tone=ACCENT)
    c.rect(x + 65, 98, 70, 40, tone=SOLID)
    c.text(x + 100, 118, "activas", TextStyle(size=SMALL_SIZE, color="var(--bg, #faf8f4)"))
    c.text(x + 100, 194, "carcasa sin tierra", NOTE)
    doble_cuadrado(c, x + 89, 212)
    c.text(x + 100, 255, "doble aislamiento (básico +", NOTE)
    c.text(x + 100, 271, "suplementario) o reforzado", NOTE)


def clase_iii(c: Canvas, x: float) -> None:
    c.text(x + 100, 24, "Clase III", TITLE)
    c.rect(x + 5, 70, 80, 70, tone=Tone(PLAIN.fill, INK))
    c.text(x + 45, 98, "fuente", SMALL)
    c.text(x + 45, 116, "clase II", SMALL)
    doble_cuadrado(c, x + 34, 150)
    c.line([(x + 85, 95), (x + 120, 95)])
    c.line([(x + 85, 115), (x + 120, 115)])
    c.rect(x + 120, 70, 75, 70, tone=ACCENT)
    c.text(x + 157, 98, "aparato", SMALL)
    c.text(x + 157, 116, "a 5 V", SMALL)
    c.text(x + 100, 194, "muy baja tensión de seguridad", NOTE)
    c.text(x + 100, 255, "la barrera de aislamiento", NOTE)
    c.text(x + 100, 271, "está en la fuente, no en", NOTE)
    c.text(x + 100, 287, "el aparato", NOTE)


def draw() -> str:
    c = Canvas(680, 300)
    clase_i(c, 10)
    clase_ii(c, 240)
    clase_iii(c, 470)
    return c.render()
