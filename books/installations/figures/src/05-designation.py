"""Capítulo 5: tres designaciones de cable descompuestas símbolo a símbolo."""

from figures.style import ACCENT, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

BOX_W, BOX_H, GAP = 96.0, 34.0, 8.0
ROW_H = 118.0
LEFT = 150.0
NAME = TextStyle(anchor="start", size=15, weight="bold", mono=True)
SUB = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
SYMBOL = TextStyle(size=15, weight="bold", mono=True)
MEANING = TextStyle(size=SMALL_SIZE)

# (designación, tensión, [(símbolo, significado en dos líneas, ¿es la R?)])
ROWS = (
    ("H07Z1-K", "450/750 V, armonizado", (
        ("H", ("norma", "armonizada"), False),
        ("07", ("450/750 V", ""), False),
        ("Z1", ("aislamiento:", "poliolefina"), False),
        ("-K", ("clase 5,", "instalación fija"), False))),
    ("RZ1-K", "0,6/1 kV, UNE 21123", (
        ("R", ("aislamiento:", "XLPE"), True),
        ("Z1", ("cubierta:", "poliolefina"), False),
        ("-K", ("clase 5,", "instalación fija"), False))),
    ("H07RN-F", "450/750 V, armonizado", (
        ("H", ("norma", "armonizada"), False),
        ("07", ("450/750 V", ""), False),
        ("R", ("aislamiento:", "goma"), True),
        ("N", ("cubierta:", "policloropreno"), False),
        ("-F", ("clase 5,", "servicio móvil"), False))),
)


def draw() -> str:
    c = Canvas(680, 30 + ROW_H * len(ROWS) + 20)
    for row, (name, sub, parts) in enumerate(ROWS):
        top = 30 + row * ROW_H
        c.text(10, top + BOX_H / 2 - 7, name, NAME)
        c.text(10, top + BOX_H / 2 + 12, sub, SUB)
        for k, (symbol, (line1, line2), is_r) in enumerate(parts):
            x = LEFT + k * (BOX_W + GAP)
            c.rect(x, top, BOX_W, BOX_H, tone=WARM if is_r else (ACCENT if k == 0 else PLAIN))
            c.text(x + BOX_W / 2, top + BOX_H / 2, symbol, SYMBOL)
            c.text(x + BOX_W / 2, top + BOX_H + 16, line1, MEANING)
            c.text(x + BOX_W / 2, top + BOX_H + 32, line2, MEANING)
    c.text(10, 30 + ROW_H * len(ROWS) + 5,
           "La misma R: XLPE en un cable de 0,6/1 kV y goma en uno de 450/750 V.",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
