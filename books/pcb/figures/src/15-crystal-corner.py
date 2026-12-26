"""Capítulo 15: la esquina del TQFP con las patillas 3 a 8, el desacoplo y el cristal."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

W, H = 640, 400
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
PIN_X = 400
PITCH = 40  # paso de patillas ampliado (0,8 mm en el TQFP real)
PINS = [(3, "GND"), (4, "VCC"), (5, "GND"), (6, "VCC"), (7, "XTAL1"), (8, "XTAL2")]
COPPER = Tone("var(--bg, #faf8f4)", INK)


def pin_y(n: int) -> float:
    return 60 + (n - 3) * PITCH


def via(c: Canvas, x: float, y: float) -> None:
    c.circle(x, y, 7, fill=MUTE)
    c.circle(x, y, 3, fill="var(--bg, #faf8f4)")


def draw() -> str:
    c = Canvas(W, H)
    c.rect(PIN_X, 30, 200, 270, tone=Tone(BLUE_BG, BLUE), radius=4)
    c.text(PIN_X + 130, 165, "ATmega328P", TextStyle(weight="600"))
    c.text(PIN_X + 130, 185, "(patillas 3 a 8)", SMALL)
    for n, name in PINS:
        y = pin_y(n)
        c.rect(PIN_X - 30, y - 6, 30, 12, tone=COPPER, radius=1)
        c.text(PIN_X + 8, y, f"{n} {name}", TextStyle(anchor="start", size=SMALL_SIZE))
    # Condensadores de desacoplo entre cada VCC y la GND vecina
    for gnd, vcc in ((3, 4), (5, 6)):
        y0, y1 = pin_y(gnd), pin_y(vcc)
        c.line([(PIN_X - 30, y0), (PIN_X - 60, y0)], color=INK, width=3)
        c.line([(PIN_X - 30, y1), (PIN_X - 60, y1)], color=INK, width=3)
        c.rect(PIN_X - 90, y0 - 4, 30, y1 - y0 + 8, tone=COPPER, radius=2)
        c.text(PIN_X - 75, (y0 + y1) / 2, "100n", TextStyle(size=SMALL_SIZE))
        via(c, PIN_X - 110, y0)
        c.line([(PIN_X - 90, y0), (PIN_X - 103, y0)], color=INK, width=3)
    c.text(PIN_X - 120, pin_y(3) - 22, "vía a masa (L2) en la almohadilla", SMALL)
    # Cristal y sus condensadores
    y7, y8 = pin_y(7), pin_y(8)
    c.line([(PIN_X - 30, y7), (PIN_X - 120, y7)], color=YEL, width=3)
    c.line([(PIN_X - 30, y8), (PIN_X - 120, y8)], color=YEL, width=3)
    c.rect(PIN_X - 170, y7 - 10, 50, y8 - y7 + 20, tone=COPPER, radius=3)
    c.text(PIN_X - 145, (y7 + y8) / 2, "Y1", TextStyle(size=SMALL_SIZE, weight="600"))
    for k, y in enumerate((y7, y8)):
        x = PIN_X - 250
        c.line([(PIN_X - 170, y), (x + 30, y)], color=YEL, width=3)
        c.rect(x, y - 8, 30, 16, tone=COPPER, radius=2)
        c.text(x + 15, y, f"C{k + 1}", TextStyle(size=SMALL_SIZE))
        c.line([(x, y), (x - 20, y), (x - 20, y8 + 40)], color=INK, width=3)
    c.line([(PIN_X - 270, y8 + 40), (PIN_X - 200, y8 + 40)], color=INK, width=3)
    via(c, PIN_X - 200, y8 + 40)
    c.rect(PIN_X - 290, y7 - 26, 270, y8 - y7 + 84, tone=Tone("none", MUTE),
           radius=8, width=THIN, dashed=True)
    c.text(PIN_X - 155, y8 + 76, "isla del oscilador: sin otras pistas dentro ni debajo", SMALL)
    note = "masa de C1 y C2: una vía al plano, cerca de la de la patilla 5"
    c.text(PIN_X - 155, y8 + 94, note, SMALL)
    return c.render()
