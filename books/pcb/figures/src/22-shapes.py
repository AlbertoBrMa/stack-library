"""Capítulo 22: las formas del DRC de juguete (cápsula y rectángulo) y el anillo de un pad."""

from figures.style import BG, BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

NOTE = TextStyle(size=SMALL_SIZE, color=INK, anchor="start")
MONO = TextStyle(size=SMALL_SIZE, color=INK, mono=True)
TITLE = TextStyle(anchor="start", weight="600")
R = 22.0  # radio de las cápsulas, en px


def capsule(c: Canvas, a: tuple[float, float], b: tuple[float, float], fill: str) -> None:
    c.line([a, b], color=fill, width=2 * R)
    c.line([a, b], color=INK, width=THIN, dashed=True)
    for q, name in ((a, "A"), (b, "B")):
        c.circle(*q, 3, fill=INK)
        c.text(q[0], q[1] - 10, name, MONO)


def draw() -> str:
    c = Canvas(640, 600)
    # 1. Dos cápsulas: la distancia entre segmentos menos los radios.
    c.text(20, 20, "Dos tramos de pista: dos cápsulas", TITLE)
    capsule(c, (80, 80), (300, 80), YEL_BG)
    capsule(c, (360, 150), (560, 150), BLUE_BG)
    c.line([(300, 80), (360, 150)], color=MUTE, width=THIN, dashed=True)
    c.arrow([(300 + 14.3, 80 + 16.7), (360 - 14.3, 150 - 16.7)], color=BLUE, start=True)
    c.text(345, 100, "separación = d(segmentos) - r₁ - r₂", NOTE)
    c.line([(80, 80), (80, 80 + R)], color=INK, width=THIN)
    c.text(88, 120, "r = ancho/2", NOTE)
    # 2. Cápsula frente a rectángulo.
    y0 = 220
    c.text(20, y0, "Una pista frente a un pad rectangular", TITLE)
    c.rect(400, y0 + 30, 90, 120, tone=Tone(YEL_BG, YEL), radius=0)
    c.text(445, y0 + 90, "pad", TextStyle(size=SMALL_SIZE, color=INK))
    capsule(c, (90, y0 + 120), (330, y0 + 120), BLUE_BG)
    c.arrow([(330 + R, y0 + 120), (400, y0 + 120)], color=BLUE, start=True)
    c.text(200, y0 + 172, "d(segmento, rectángulo) - r; cero si un extremo cae dentro",
           TextStyle(size=SMALL_SIZE, color=INK))
    # 3. El anillo de un pad pasante, en corte.
    y1 = 430
    c.text(20, y1, "Un pad pasante en corte: el anillo", TITLE)
    top, bottom = y1 + 40, y1 + 120
    c.rect(150, top + 8, 140, bottom - top - 16, tone=Tone(BG, MUTE), radius=0, width=THIN)
    c.rect(350, top + 8, 90, bottom - top - 16, tone=Tone(BG, MUTE), radius=0, width=THIN)
    c.text(160, (top + bottom) / 2, "FR-4", TextStyle(size=SMALL_SIZE, color=MUTE,
                                                     anchor="start"))
    left, right, hl, hr = 240, 400, 290, 350
    for y in (top, bottom - 8):
        c.rect(left, y, hl - left, 8, tone=Tone(YEL, YEL), radius=0, width=0)
        c.rect(hr, y, right - hr, 8, tone=Tone(YEL, YEL), radius=0, width=0)
    c.rect(hl - 3, top, 3, bottom - top, tone=Tone(YEL, YEL), radius=0, width=0)
    c.rect(hr, top, 3, bottom - top, tone=Tone(YEL, YEL), radius=0, width=0)
    c.arrow([(left, top - 14), (right, top - 14)], color=INK, start=True)
    c.text((left + right) / 2, top - 26, "diámetro del pad d", MONO)
    c.arrow([(hl, bottom + 16), (hr, bottom + 16)], color=BLUE, start=True)
    c.text((hl + hr) / 2, bottom + 30, "taladro t", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                              mono=True))
    c.arrow([(left, bottom + 16), (hl, bottom + 16)], color=YEL, start=True)
    c.text((left + hl) / 2, bottom + 30, "anillo", TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(470, top + 6, "anillo = (d - t)/2", NOTE)
    c.text(470, top + 26, "lo que queda de cobre", TextStyle(size=SMALL_SIZE, color=MUTE,
                                                            anchor="start"))
    c.text(470, top + 44, "si la broca cae centrada", TextStyle(size=SMALL_SIZE, color=MUTE,
                                                               anchor="start"))
    return c.render()
