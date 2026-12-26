"""Capítulo 14: las marcas de las resistencias SMD y su valor."""

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

BODY = Tone(INK, INK)
END = Tone(BG, MUTE)
# (marca, encapsulado, ancho en px, sistema, valor)
PARTS = [
    ("103", "1206", 96, "3 cifras: 10 y 3 ceros", "10 kΩ"),
    ("4422", "0805", 80, "4 cifras: 442 y 2 ceros", "44,2 kΩ"),
    ("R100", "1206", 96, "R = coma", "0,1 Ω"),
    ("29A", "0603", 64, "EIA-96: n.º 29 = 196, A = \N{MULTIPLICATION SIGN}1", "196 Ω"),
    ("10C", "0603", 64, "EIA-96: n.º 10 = 124, C = \N{MULTIPLICATION SIGN}100", "12,4 kΩ"),
]
ROW = 80.0


def resistor(c: Canvas, x: float, y: float, w: float, mark: str | None) -> None:
    h = w * 0.5
    cap = w * 0.16
    c.rect(x, y, cap, h, tone=END, radius=2)
    c.rect(x + w - cap, y, cap, h, tone=END, radius=2)
    c.rect(x + cap, y, w - 2 * cap, h, tone=BODY, radius=0)
    if mark:
        c.text(x + w / 2, y + h / 2, mark,
               TextStyle(size=14, mono=True, weight="700", color=BG))


def draw() -> str:
    c = Canvas(560, ROW * len(PARTS) + 70)
    label = TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE)
    for k, (mark, size, w, system, value) in enumerate(PARTS):
        y = 14 + k * ROW
        resistor(c, 20 + (96 - w) / 2, y, w, mark)
        c.text(68, y + w * 0.5 + 14, size, TextStyle(size=SMALL_SIZE, color=MUTE))
        c.text(140, y + w * 0.25, system, label)
        c.text(440, y + w * 0.25, value, TextStyle(size=14, anchor="start", weight="700",
                                                   color=BLUE))
    y = 14 + len(PARTS) * ROW + 10
    resistor(c, 52, y, 32, None)
    c.text(68, y + 30, "0402", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.rect(100, y, 40, 20, tone=Tone(YEL_BG, YEL), radius=2)
    c.text(120, y + 34, "MLCC", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(160, y + 10, "sin marca: solo se puede medir", TextStyle(size=14, anchor="start",
                                                                     color=INK))
    return c.render()
