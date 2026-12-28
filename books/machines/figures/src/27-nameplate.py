"""Capítulo 27: la placa de características del motor de referencia (calculada con el modelo)."""

from figures.style import INK, MUTE, MUTED, PLAIN, SMALL_SIZE
from figures.svg import Canvas, TextStyle

ROWS = (
    (("3~ Mot.", 30), ("IEC 60034-1", 330)),
    (("400 V Y", 30), ("7,46 A", 150), ("230 V Δ", 260), ("12,9 A", 380), ("50 Hz", 490)),
    (("4,0 kW", 30), ("1449 min⁻¹", 150), ("cos φ 0,88", 330)),
    (("η 100 %: 88,2", 30), ("75 %: 88,7", 210), ("50 %: 87,6", 350), ("IE2", 500)),
    (("S1", 30), ("IP55", 100), ("IC 411", 190), ("Th.Cl. 155 (F)", 300), ("ΔT B", 470)),
    (("año 2026", 30),),
)


def draw() -> str:
    c = Canvas(620, 330)
    c.rect(10, 10, 600, 310, tone=PLAIN, radius=10, width=2)
    for x in (24, 586):
        for y in (24, 306):
            c.circle(x, y, 5, fill="none", stroke=MUTE)
    style = TextStyle(anchor="start", color=INK, mono=True)
    for row, cells in enumerate(ROWS):
        y = 50 + 40 * row
        if row < len(ROWS) - 1:
            c.line([(30, y + 20), (590, y + 20)], color=MUTE, width=1)
        for text, x in cells:
            c.text(x, y, text, style)
    c.rect(170, 262, 420, 46, tone=MUTED, radius=4, dashed=True, width=1)
    note = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(182, 277, "Motor de referencia del libro: valores del modelo", note)
    c.text(182, 295, "con 98 W de hierro (hipótesis), no un catálogo", note)
    return c.render()
