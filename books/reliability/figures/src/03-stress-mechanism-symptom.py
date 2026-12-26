"""Capítulo 3: de cada esfuerzo a su mecanismo y de cada mecanismo a su síntoma."""

from figures.style import ACCENT, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

ROWS = [
    ("temperatura, rizado", "secado del electrolito", "ESR alta, más rizado"),
    ("flexión de la placa", "grieta en el cerámico", "corto o fuga en la alimentación"),
    ("ciclos térmicos, vibración", "fatiga de la soldadura", "intermitente con calor o al tocar"),
    ("densidad de corriente", "electromigración", "abierto dentro del chip"),
    ("descarga electrostática", "daño del óxido o la unión", "fuga; falla semanas después"),
    ("maniobras con carga", "erosión de los contactos", "no cierra, se pega o calienta"),
    ("humedad, micromovimientos", "corrosión", "intermitente al tocar el conector"),
]
HEADERS = ("esfuerzo", "mecanismo", "síntoma")
TONES = (WARM, ACCENT, PLAIN)
COL_W, GAP, ROW_H, ROW_GAP, TOP = 206, 24, 34, 9, 36
TEXT = TextStyle(size=SMALL_SIZE)


def draw() -> str:
    c = Canvas(2 * GAP + 3 * COL_W + 10, TOP + len(ROWS) * (ROW_H + ROW_GAP) + 4)
    xs = [5 + k * (COL_W + GAP) for k in range(3)]
    for x, header in zip(xs, HEADERS, strict=True):
        c.text(x + COL_W / 2, 16, header, TextStyle(size=SMALL_SIZE, color=MUTE))
    for i, row in enumerate(ROWS):
        y = TOP + i * (ROW_H + ROW_GAP)
        for x, label, tone in zip(xs, row, TONES, strict=True):
            c.rect(x, y, COL_W, ROW_H, tone=tone)
            c.text(x + COL_W / 2, y + ROW_H / 2, label, TEXT)
        for x in xs[:2]:
            c.arrow([(x + COL_W, y + ROW_H / 2), (x + COL_W + GAP, y + ROW_H / 2)])
    return c.render()
