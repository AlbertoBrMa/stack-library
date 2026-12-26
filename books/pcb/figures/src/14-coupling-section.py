"""Capítulo 14: corte de dos microstrips vecinas con su acoplamiento capacitivo e inductivo."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

W, H = 640, 300
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
X_AGG, X_VIC = 230, 410
TRACE_Y, PLANE_Y = 150, 214
TRACE_W = 70


def capacitor(c: Canvas, x0: float, y0: float, x1: float, y1: float, label: str) -> None:
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    horizontal = abs(x1 - x0) > abs(y1 - y0)
    if horizontal:
        c.line([(x0, y0), (mx - 5, my)], color=BLUE, width=THIN)
        c.line([(mx + 5, my), (x1, y1)], color=BLUE, width=THIN)
        c.line([(mx - 5, my - 10), (mx - 5, my + 10)], color=BLUE)
        c.line([(mx + 5, my - 10), (mx + 5, my + 10)], color=BLUE)
        c.text(mx, my - 22, label, TextStyle(size=SMALL_SIZE, color=BLUE))
    else:
        c.line([(x0, y0), (mx, my - 5)], color=BLUE, width=THIN)
        c.line([(mx, my + 5), (x1, y1)], color=BLUE, width=THIN)
        c.line([(mx - 10, my - 5), (mx + 10, my - 5)], color=BLUE)
        c.line([(mx - 10, my + 5), (mx + 10, my + 5)], color=BLUE)
        c.text(mx + 16, my, label, TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))


def draw() -> str:
    c = Canvas(W, H)
    c.rect(60, TRACE_Y + 8, 520, PLANE_Y - TRACE_Y - 8, tone=Tone(YEL_BG, "none"), radius=0)
    c.rect(60, PLANE_Y, 520, 10, tone=Tone(MUTE, "none"), radius=1)
    c.text(70, PLANE_Y + 26, "plano de masa (L2)", TextStyle(anchor="start", size=SMALL_SIZE))
    c.text(575, TRACE_Y + 34, "prepreg", TextStyle(anchor="end", size=SMALL_SIZE, color=YEL))
    for x, name in ((X_AGG, "agresora"), (X_VIC, "víctima")):
        c.rect(x - TRACE_W / 2, TRACE_Y, TRACE_W, 8, tone=Tone(INK, "none"), radius=1)
        c.text(x, TRACE_Y - 118, name, TextStyle(weight="600"))
    capacitor(c, X_AGG + TRACE_W / 2, TRACE_Y + 4, X_VIC - TRACE_W / 2, TRACE_Y + 4, "Cm")
    capacitor(c, X_AGG, TRACE_Y + 8, X_AGG, PLANE_Y, "C")
    capacitor(c, X_VIC, TRACE_Y + 8, X_VIC, PLANE_Y, "C")
    # Campo magnético de la agresora: circunferencias que alcanzan a la víctima
    for r in (34, 62, 96):
        c.path(
            f"M {X_AGG - r} {TRACE_Y + 4} A {r} {r} 0 0 1 {X_AGG + r} {TRACE_Y + 4}",
            stroke=YEL,
            width=THIN,
        )
    c.text(X_VIC + 50, TRACE_Y - 56, "campo de la agresora;",
           TextStyle(anchor="start", size=SMALL_SIZE, color=YEL))
    c.text(X_VIC + 50, TRACE_Y - 40, "Lm: parte del flujo",
           TextStyle(anchor="start", size=SMALL_SIZE, color=YEL))
    c.text(X_VIC + 50, TRACE_Y - 24, "rodea a la víctima",
           TextStyle(anchor="start", size=SMALL_SIZE, color=YEL))
    note = "dV/dt de la agresora empuja corriente por Cm; dI/dt induce tensión por Lm"
    c.text(W / 2, H - 14, note, SMALL)
    return c.render()
