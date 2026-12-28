"""Capítulo 3: el transformador T1 en ohmios (con su ideal) y en p.u. (sin él)."""

from figures import grid_oneline as one
from figures.style import ACCENT, MUTE, PLAIN, SMALL_SIZE
from figures.svg import Canvas, TextStyle

R = 16.0                      # radio de los círculos del transformador ideal
IDEAL_X = 170.0               # centro del transformador ideal
IDEAL_HALF = one.transformer_length(R) / 2
TITLE = TextStyle(anchor="start", weight="600")
NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def _node(c: Canvas, x: float, y: float, label: str) -> None:
    c.line([(x, y - 26), (x, y + 26)], width=one.BUS_WIDTH)
    c.text(x, y - 40, label, TextStyle(size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(640, 310)
    # Arriba: magnitudes reales.
    y = 90.0
    c.text(20, 22, "En ohmios", TITLE)
    _node(c, 40, y, "220 kV")
    c.line([(40, y), (IDEAL_X - IDEAL_HALF, y)])
    right = one.transformer(c, IDEAL_X - IDEAL_HALF, y, "ideal 220/20 kV", horizontal=True,
                            radius=R)
    c.line([right, (270, y)])
    c.rect(270, y - 16, 230, 32, tone=PLAIN, radius=4)
    c.text(385, y, "Zcc = 0,0024 + j0,0960 Ω")
    c.line([(500, y), (580, y)])
    _node(c, 580, y, "20 kV")
    c.text(270, y + 34, "vista desde 220 kV sería 121 veces mayor: 0,29 + j11,6 Ω", NOTE)
    # Abajo: por unidad.
    y = 250.0
    c.text(20, 172, "Por unidad (Sb = 100 MVA, Ub = 220 y 20 kV)", TITLE)
    _node(c, 40, y, "N1")
    c.line([(40, y), (200, y)])
    c.rect(200, y - 16, 240, 32, tone=ACCENT, radius=4)
    c.text(320, y, "z = 0,0006 + j0,0240 p.u.")
    c.line([(440, y), (580, y)])
    _node(c, 580, y, "G1")
    c.text(200, y + 34, "la misma desde los dos lados: el ideal es 1:1", NOTE)
    return c.render()
