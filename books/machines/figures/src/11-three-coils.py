"""Capítulo 11: tres bobinas a 120° con una brújula en el centro, y el inversor del libro."""

from figures.mach_induction import radial_coil
from figures.style import ACCENT, BG, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

CENTER = (490.0, 200.0)
MONO = TextStyle(size=SMALL_SIZE, anchor="start", mono=True)
MONO_END = TextStyle(size=SMALL_SIZE, anchor="end", mono=True)
NOTE = TextStyle(size=SMALL_SIZE, anchor="start")
ROWS = [("PB1", "IN1"), ("PB2", "IN2"), ("PB3", "IN3"), ("PD5-7", "EN1-3"), ("PD4", "nSLEEP")]


def draw() -> str:
    c = Canvas(700, 400)
    c.rect(20, 40, 130, 170, tone=ACCENT)
    c.text(85, 62, "ATmega328P", TextStyle(weight="600"))
    c.text(85, 80, "16 MHz", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.rect(220, 40, 120, 170, tone=PLAIN)
    c.text(280, 62, "DRV8313", TextStyle(weight="600"))
    c.text(280, 80, "12 V", TextStyle(size=SMALL_SIZE, color=MUTE))
    for k, (pin, inp) in enumerate(ROWS):
        y = 108 + 20 * k
        c.text(146, y, pin, MONO_END)
        c.text(224, y, inp, MONO)
        c.line([(150, y), (220, y)], color=INK)
    for k in range(3):
        y = 108 + 20 * k
        c.text(336, y, f"OUT{k + 1}", MONO_END)
        c.line([(340, y), (360, y)], color=INK)
    c.line([(360, 108), (360, 148)], color=INK)
    c.arrow([(360, 128), (390, 128)], color=INK)
    c.text(280, 230, "OUT1, OUT2, OUT3 a las bobinas", TextStyle(size=SMALL_SIZE, color=MUTE))
    for k, name in enumerate("abc"):
        radial_coil(c, CENTER, 120 * k, 80, 60, 30, f"{name} · OUT{k + 1}")
    c.circle(*CENTER, 30, fill=BG, stroke=INK)
    cx, cy = CENTER
    c.polygon([(cx - 24, cy), (cx, cy - 4), (cx, cy + 4)], fill=MUTE)
    c.polygon([(cx + 24, cy), (cx, cy - 4), (cx, cy + 4)], fill=YEL)
    c.text(cx, cy + 44, "brújula", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(20, 280, "Finales de las tres bobinas unidos", NOTE)
    c.text(20, 298, "en el punto de estrella N.", NOTE)
    blue = TextStyle(size=SMALL_SIZE, anchor="start", color=BLUE)
    c.text(20, 330, "Núcleos: tornillos M8; extremos a", blue)
    c.text(20, 348, "40 mm del centro, ejes a 120°.", blue)
    return c.render()
