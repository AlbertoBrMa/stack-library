"""Capítulo 3: corte de un MLCC soldado sobre una placa que se dobla, con la grieta a 45°."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

BODY_L, BODY_R, BODY_T, BODY_B = 200, 440, 90, 170
TERM_W = 34
NOTE = TextStyle(size=SMALL_SIZE, anchor="start")


def draw() -> str:
    c = Canvas(640, 330)
    # Placa doblada: un arco suave que baja por los extremos.
    c.path("M 40 230 Q 320 170 600 230 L 600 256 Q 320 196 40 256 Z", fill=YEL_BG, stroke=YEL)
    c.text(560, 270, "placa", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.arrow([(70, 200), (60, 236)], color=MUTE)
    c.arrow([(570, 200), (580, 236)], color=MUTE)
    c.text(320, 300, "la placa se dobla al atornillarla o al separar el panel",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    # Almohadillas y filetes de soldadura.
    for x0 in (BODY_L - 18, BODY_R - TERM_W + 2):
        c.path(f"M {x0} 202 L {x0 + TERM_W + 16} 200 L {x0 + TERM_W + 16} 194 "
               f"L {x0} 196 Z", fill=INK, stroke=INK)
    c.path(f"M {BODY_L - 18} 196 Q {BODY_L - 4} 150 {BODY_L} {BODY_T + 20} "
           f"L {BODY_L} 192 Z", fill=MUTE, stroke=MUTE)
    c.path(f"M {BODY_R + 18} 196 Q {BODY_R + 4} 150 {BODY_R} {BODY_T + 20} "
           f"L {BODY_R} 192 Z", fill=MUTE, stroke=MUTE)
    # Cuerpo cerámico y terminales.
    c.path(f"M {BODY_L} {BODY_T} H {BODY_R} V 192 H {BODY_L} Z", fill=BLUE_BG, stroke=BLUE)
    for x0 in (BODY_L, BODY_R - TERM_W):
        c.path(f"M {x0} {BODY_T} h {TERM_W} V 192 h {-TERM_W} Z", fill=MUTE, stroke=INK)
    # Electrodos alternos.
    for k in range(7):
        y = BODY_T + 14 + k * 13
        if k % 2 == 0:
            c.line([(BODY_L + TERM_W, y), (BODY_R - TERM_W - 24, y)], color=INK)
        else:
            c.line([(BODY_L + TERM_W + 24, y), (BODY_R - TERM_W, y)], color=INK)
    # La grieta: desde el borde inferior del terminal izquierdo, en diagonal hacia arriba.
    x0, y0 = BODY_L + TERM_W, 192
    c.line([(x0, y0), (x0 + 18, y0 - 22), (x0 + 30, y0 - 40), (x0 + 52, y0 - 66)],
           color=YEL, width=3)
    c.arrow([(x0 + 60, 62), (x0 + 46, y0 - 56)], color=YEL)
    for k, line in enumerate(("grieta a unos 45°: une electrodos",
                              "de polaridad opuesta, y la humedad",
                              "que entra da fugas y, al final, un corto")):
        c.text(x0 + 20, 12 + 17 * k, line, NOTE)
    c.text(BODY_L + TERM_W / 2, BODY_T - 12, "terminal", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(BODY_R - TERM_W / 2, BODY_T - 12, "terminal", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
