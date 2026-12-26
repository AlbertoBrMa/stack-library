"""Capítulo 13: diagrama de rebotes de una salida de 15 Ω en una pista de 50 Ω abierta."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

XS, XL = 170, 470
Y0, DY = 70, 52
VS, RS, Z0 = 3.3, 15.0, 50.0
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    c = Canvas(640, Y0 + 6 * DY + 50)
    g_s = (RS - Z0) / (RS + Z0)
    wave = VS * Z0 / (RS + Z0)
    c.line([(XS, Y0 - 10), (XS, Y0 + 6 * DY + 10)], color=INK)
    c.line([(XL, Y0 - 10), (XL, Y0 + 6 * DY + 10)], color=INK)
    c.text(XS, Y0 - 44, "emisor", TextStyle(weight="600"))
    c.text(XS, Y0 - 26, "Rs = 15 Ω, Γ = \N{MINUS SIGN}0,54", SMALL)
    c.text(XL, Y0 - 44, "receptor", TextStyle(weight="600"))
    c.text(XL, Y0 - 26, "abierto, Γ = +1", SMALL)
    c.arrow([(600, Y0), (600, Y0 + 6 * DY)], color=MUTE, width=THIN)
    c.text(608, Y0 + 3 * DY, "t", TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    v_far = 0.0
    for k in range(6):
        y0, y1 = Y0 + k * DY, Y0 + (k + 1) * DY
        going = k % 2 == 0
        a, b = ((XS, y0), (XL, y1)) if going else ((XL, y0), (XS, y1))
        color = BLUE if wave > 0 else YEL
        c.arrow([a, b], color=color)
        label = f"{wave:+.2f} V".replace(".", ",").replace("-", "\N{MINUS SIGN}")
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        c.backdrop(mx - 34, my - 9, 68, 18, radius=4)
        c.text(mx, my, label, TextStyle(size=SMALL_SIZE, color=color))
        if going:
            v_far += 2 * wave
            text = f"{v_far:.2f} V".replace(".", ",")
            c.text(XL + 12, y1, text, TextStyle(anchor="start", size=SMALL_SIZE))
            c.text(XL + 70, y1, f"a {k + 1} td", SMALL)
        else:
            wave *= g_s
    c.text(XL + 40, Y0 + 6 * DY + 30, "tensión en el receptor", SMALL)
    c.text(XS - 12, Y0 + 6 * DY + 30, "cada rebote en el emisor cambia de signo", SMALL)
    return c.render()
