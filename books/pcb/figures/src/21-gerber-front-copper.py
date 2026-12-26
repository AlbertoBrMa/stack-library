"""Capítulo 21: lo que dibuja el Gerber de la cara superior de led-demo, leído de sus órdenes."""

import re

from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

# El cuerpo del Gerber de F.Cu de led-demo exportado con KiCad 10.0.9 (el mismo del capítulo).
GERBER = """%ADD10R,1.800000X1.800000*%
%ADD11C,1.800000*%
%ADD12C,1.600000*%
%ADD13R,1.700000X1.700000*%
%ADD14C,1.700000*%
%ADD15C,0.500000*%
D10*
%TO.P,D1,1*%
%TO.N,GND*%
X124000000Y-108730000D03*
D11*
%TO.P,D1,2*%
%TO.N,/LED_A*%
X121460000Y-108730000D03*
%TD*%
D12*
%TO.P,R1,1*%
%TO.N,+5V*%
X109000000Y-108730000D03*
%TO.P,R1,2*%
%TO.N,/LED_A*%
X116620000Y-108730000D03*
%TD*%
D13*
%TO.P,J1,1*%
%TO.N,+5V*%
X104000000Y-108730000D03*
D14*
%TO.P,J1,2*%
%TO.N,GND*%
X104000000Y-111270000D03*
%TD*%
%TO.N,/LED_A*%
D15*
X116620000Y-108730000D02*
X121460000Y-108730000D01*
%TO.N,+5V*%
X104000000Y-108730000D02*
X109000000Y-108730000D01*
M02*
"""
S = 26.0
X0, Y0 = 101.0, -107.0  # esquina de arriba a la izquierda de la vista, en mm del Gerber
SMALL = TextStyle(size=SMALL_SIZE, color=INK)
CODE = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True)


LABEL_BELOW_Y, LABEL_BELOW_X = -110.0, 123.0   # pads con el rótulo debajo (mm del Gerber)


def px(x: float, y: float) -> tuple[float, float]:
    return ((x - X0) * S + 10, (Y0 - y) * S + 70)


def flash(c: Canvas, at: tuple[float, float], aperture: tuple[str, float, float], pad: str,
          code: str) -> None:
    """Un destello (D03): la apertura estampada en `at`, con su pad, su apertura y su red."""
    shape, w, h = aperture
    cx, cy = px(*at)
    if shape == "C":
        c.circle(cx, cy, w / 2 * S, fill=YEL)
    else:
        c.rect(cx - w / 2 * S, cy - h / 2 * S, w * S, h * S, tone=Tone(YEL, YEL), radius=0,
               width=0)
    below = at[1] < LABEL_BELOW_Y or at[0] > LABEL_BELOW_X
    ty = cy + (40 if below else -40)
    c.text(cx, ty, pad, SMALL)
    c.text(cx, ty + (15 if below else -15), code, CODE)


def draw() -> str:
    c = Canvas(640, 280)
    apertures: dict[int, tuple[str, float, float]] = {}
    current, point, pad, net = 0, (0.0, 0.0), "", ""
    for cmd in re.findall(r"%[^%]*%|[^%*\s][^*]*\*", GERBER):
        cmd = cmd.strip("%*")
        if m := re.fullmatch(r"ADD(\d+)([RC]),([\d.]+)(?:X([\d.]+))?", cmd):
            apertures[int(m[1])] = (m[2], float(m[3]), float(m[4] or m[3]))
        elif m := re.fullmatch(r"TO\.P,([^,]+),(.+)", cmd):
            pad = f"{m[1]}-{m[2]}"
        elif m := re.fullmatch(r"TO\.N,(.+)", cmd):
            net = m[1]
        elif m := re.fullmatch(r"D(\d\d+)", cmd):
            current = int(m[1])
        elif m := re.fullmatch(r"X(-?\d+)Y(-?\d+)D0([123])", cmd):
            new = (int(m[1]) / 1e6, int(m[2]) / 1e6)
            shape, w, h = apertures[current]
            if m[3] == "1":
                c.line([px(*point), px(*new)], color=YEL, width=w * S)
                mid = px((point[0] + new[0]) / 2, new[1])
                c.text(mid[0], mid[1] - 22, f"D15 · {net}", CODE)
                c.text(mid[0], mid[1] + 20, "D02 → D01", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                                  mono=True))
            elif m[3] == "3":
                flash(c, new, (shape, w, h), pad, f"D{current} · {net}")
            point = new
    for x in (104.0, 109.0, 116.62, 121.46, 124.0):
        c.circle(*px(x, -108.73), 2, fill=BG)
    c.circle(*px(104.0, -111.27), 2, fill=BG)
    c.text(630, 268, "destellos: D03", TextStyle(size=SMALL_SIZE, color=BLUE, anchor="end",
                                                 mono=True))
    c.line([(10, 268), (10 + S, 268)], color=MUTE, width=THIN)
    c.text(16 + S, 268, "1 mm", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    return c.render()
