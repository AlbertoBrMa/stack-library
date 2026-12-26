"""Capítulo 23: la plantilla sobre un pad y la relación de áreas."""

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

TITLE = TextStyle(anchor="start", weight="600")
NOTE = TextStyle(size=SMALL_SIZE, color=INK, anchor="start")
MUTED = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
STEEL = Tone(BG, INK)
PASTE = Tone(YEL_BG, YEL)


def draw() -> str:
    c = Canvas(640, 490)
    # Corte.
    c.text(20, 22, "En corte", TITLE)
    top, t = 70.0, 40.0          # cara superior de la plantilla y su grueso en px
    left, right = 230.0, 330.0   # bordes de la abertura (ancho W)
    c.rect(60, top, left - 60, t, tone=STEEL, radius=0)
    c.rect(right, top, 520 - right, t, tone=STEEL, radius=0)
    c.text(110, top + t / 2, "acero", MUTED)
    c.rect(left, top, right - left, t, tone=PASTE, radius=0)
    c.text((left + right) / 2, top + t / 2, "pasta", TextStyle(size=SMALL_SIZE, color=INK))
    board = top + t
    c.rect(left, board, right - left, 8, tone=Tone(YEL, YEL), radius=0, width=0)
    c.rect(60, board + 8, 460, 34, tone=Tone(BG, MUTE), radius=0, width=THIN)
    c.text(70, board + 25, "placa", MUTED)
    c.line([(right - 6, board + 4), (right + 40, board + 56)], color=YEL, width=THIN)
    c.text(right + 46, board + 58, "pad", TextStyle(size=SMALL_SIZE, color=YEL, anchor="start"))
    c.arrow([(left, top - 16), (right, top - 16)], color=INK, start=True)
    c.text((left + right) / 2, top - 28, "W", TextStyle(size=SMALL_SIZE, color=INK, mono=True))
    c.arrow([(540, top), (540, board)], color=INK, start=True)
    c.text(550, top + t / 2, "t", TextStyle(size=SMALL_SIZE, color=INK, mono=True,
                                            anchor="start"))
    for x in (left, right):
        c.line([(x, top), (x, board)], color=BLUE, width=3)
    c.text(60, board + 84, "Las paredes (en azul) retienen la pasta al levantar la plantilla;",
           NOTE)
    c.text(60, board + 102, "el pad la sujeta. Gana el pad si su área es bastante mayor.", NOTE)
    # Vista en planta.
    y0 = 270.0
    c.text(20, y0, "Desde arriba", TITLE)
    ox, oy, length, w = 80.0, y0 + 40, 220.0, 100.0
    c.rect(ox, oy, length, w, tone=PASTE, radius=0, width=0)
    c.rect(ox, oy, length, w, tone=Tone("none", BLUE), radius=0, width=3)
    c.text(ox + length / 2, oy + w / 2 - 9, "área del pad", TextStyle(size=SMALL_SIZE,
                                                                       color=INK))
    c.text(ox + length / 2, oy + w / 2 + 9, "L · W", TextStyle(size=SMALL_SIZE, color=INK,
                                                                mono=True))
    c.arrow([(ox, oy + w + 16), (ox + length, oy + w + 16)], color=INK, start=True)
    c.text(ox + length / 2, oy + w + 30, "L", TextStyle(size=SMALL_SIZE, color=INK, mono=True))
    c.arrow([(ox - 16, oy), (ox - 16, oy + w)], color=INK, start=True)
    c.text(ox - 28, oy + w / 2, "W", TextStyle(size=SMALL_SIZE, color=INK, mono=True))
    tx = 340.0
    c.text(tx, oy + 4, "paredes: 2 · (L + W) · t", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                               anchor="start", mono=True))
    c.text(tx, oy + 34, "relación de áreas =", NOTE)
    c.text(tx, oy + 52, "L·W / (2·(L + W)·t) ≥ 0,66", TextStyle(size=SMALL_SIZE, color=INK,
                                                                  anchor="start", mono=True))
    c.text(tx, oy + 82, "relación de aspecto =", NOTE)
    c.text(tx, oy + 100, "W / t ≥ 1,5", TextStyle(size=SMALL_SIZE, color=INK, anchor="start",
                                                    mono=True))
    return c.render()
