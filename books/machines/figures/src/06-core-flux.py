"""Capítulo 6: flujo principal y flujos de dispersión en un núcleo de dos columnas."""

from figures.mach_transformer import core, winding
from figures.style import BLUE, INK, SMALL_SIZE, WARM, YEL
from figures.svg import Canvas, TextStyle

LEG = 44
TOP, BOTTOM = 40, 270


def draw() -> str:
    c = Canvas(640, 320)
    left, right = core(c, 170, TOP, 300, BOTTOM - TOP, 2, LEG)
    # Flujo principal: un rectángulo que recorre el centro de las chapas, en sentido horario.
    x0, x1 = left[0], right[0]
    y0, y1 = TOP + LEG / 2, BOTTOM - LEG / 2
    c.line([(x0, y1), (x0, y0), (x1, y0), (x1, y1), (x0, y1)], color=BLUE, width=3)
    for tail, tip in (((290, y0), (330, y0)), ((350, y1), (310, y1))):
        c.arrow([tail, tip], color=BLUE, width=3)
    c.text(320, TOP - 18, "flujo principal Φ", TextStyle(color=BLUE))
    winding(c, left, 70, 130, "", tone=WARM)
    winding(c, right, 70, 130, "", tone=WARM)
    label = TextStyle(color=INK)
    c.text(left[0], BOTTOM + 20, "primario N1 = 3.065", label)
    c.text(right[0], BOTTOM + 20, "secundario N2 = 192", label)
    # Dispersión: lazos discontinuos que abrazan un solo devanado y se cierran por el aire.
    for cx, side, name in ((left[0], -1, "Φd1"), (right[0], 1, "Φd2")):
        outer = cx + side * 58
        inner = cx - side * 50
        c.line([(inner, 112), (outer, 112), (outer, 198), (inner, 198), (inner, 112)],
               color=YEL, dashed=True)
        anchor = "start" if side > 0 else "end"
        c.text(outer + side * 8, 155, name, TextStyle(anchor=anchor, color=YEL))
    # Terminales.
    style = TextStyle(anchor="end", size=SMALL_SIZE, color=INK)
    c.line([(left[0] - 35, 100), (70, 100)])
    c.line([(left[0] - 35, 210), (70, 210)])
    c.text(62, 100, "i1 →", style)
    c.text(62, 155, "v1", style)
    end = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
    c.line([(right[0] + 35, 100), (570, 100)])
    c.line([(right[0] + 35, 210), (570, 210)])
    c.text(578, 100, "→ i2", end)
    c.text(578, 155, "v2", end)
    return c.render()
