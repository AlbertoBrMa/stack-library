"""Capítulo 13: cortes de una microstrip del apilado de referencia y de una stripline."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

W = 640
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
LEFT = TextStyle(anchor="start", size=SMALL_SIZE)
COPPER = Tone(INK, "none")
PLANE = Tone(MUTE, "none")
X0, X1 = 60, 460
SCALE = 160  # píxeles por milímetro en vertical (los espesores de cobre, exagerados)


def layer(c: Canvas, y: float, h: float, tone: Tone, label: str) -> None:
    c.rect(X0, y, X1 - X0, h, tone=tone, radius=0)
    c.text(X1 + 12, y + h / 2, label, LEFT)


def dimension(c: Canvas, x: float, y0: float, y1: float, text: str) -> None:
    c.arrow([(x, (y0 + y1) / 2), (x, y0)], color=MUTE, width=THIN)
    c.arrow([(x, (y0 + y1) / 2), (x, y1)], color=MUTE, width=THIN)
    c.text(x - 6, (y0 + y1) / 2, text, TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))


def microstrip(c: Canvas, top: float) -> None:
    title = TextStyle(anchor="start", weight="600")
    c.text(X0, top + 10, "Microstrip: L1 sobre el plano de masa L2", title)
    y = top + 50
    trace_w = 0.353 * SCALE
    xc = (X0 + X1) / 2
    c.rect(xc - trace_w / 2, y, trace_w, 8, tone=COPPER, radius=1)
    c.text(xc, y - 14, "w = 0,353 mm (50 Ω)", TextStyle(size=SMALL_SIZE, color=BLUE))
    c.text(X1 + 12, y + 4, "L1: pista, 35 \N{MICRO SIGN}m", LEFT)
    pre = 0.2 * SCALE
    layer(c, y + 8, pre, Tone(YEL_BG, "none"), "prepreg 0,2 mm, εr = 4,4")
    dimension(c, X0 + 40, y + 8, y + 8 + pre, "h")
    layer(c, y + 8 + pre, 7, PLANE, "L2: plano de masa")
    layer(c, y + 15 + pre, 34, Tone(YEL_BG, "none"), "núcleo ≈ 1,1 mm (cortado)")
    c.line([(X0, y + 32 + pre), (X1, y + 32 + pre)], color=YEL, width=THIN, dashed=True)
    note = "aire encima: parte del campo va por fuera del FR-4 (εeff ≈ 3,18)"
    c.text(xc, y + 34 + pre + 26, note, SMALL)


def stripline(c: Canvas, top: float) -> None:
    title = TextStyle(anchor="start", weight="600")
    c.text(X0, top + 10, "Stripline: pista entre dos planos", title)
    y = top + 36
    b = 0.5 * SCALE
    layer(c, y, 7, PLANE, "plano")
    c.rect(X0, y + 7, X1 - X0, b, tone=Tone(YEL_BG, "none"), radius=0)
    c.text(X1 + 12, y + 7 + b / 2 + 14, "FR-4, εr = 4,4", LEFT)
    trace_w = 0.231 * SCALE
    xc = (X0 + X1) / 2
    c.rect(xc - trace_w / 2, y + 7 + b / 2 - 2, trace_w, 4, tone=COPPER, radius=1)
    c.text(xc, y + 7 + b / 2 - 16, "w = 0,231 mm (50 Ω)", TextStyle(size=SMALL_SIZE, color=BLUE))
    c.text(X1 + 12, y + 7 + b / 2 - 6, "pista centrada", LEFT)
    layer(c, y + 7 + b, 7, PLANE, "plano")
    dimension(c, X0 + 40, y + 7, y + 7 + b, "b = 0,5 mm")
    c.text(xc, y + 14 + b + 22, "todo el campo dentro del FR-4: εeff = εr", SMALL)


def draw() -> str:
    c = Canvas(W, 360)
    microstrip(c, 0)
    stripline(c, 190)
    return c.render()
