"""Capítulo 12: el frente de onda avanza por una microstrip y arrastra su corriente de retorno."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

W, H = 640, 250
X0, X1 = 110, 600
FRONT = 400
TRACE_Y, PLANE_Y = 92, 150
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
CHARGE = TextStyle(size=SMALL_SIZE, color=BLUE, weight="600")


def draw() -> str:
    c = Canvas(W, H)
    c.rect(X0, TRACE_Y + 4, X1 - X0, PLANE_Y - TRACE_Y - 8, tone=Tone(YEL_BG, "none"), radius=0)
    c.text(X1 - 6, (TRACE_Y + PLANE_Y) / 2, "dieléctrico",
           TextStyle(anchor="end", size=SMALL_SIZE, color=YEL))
    c.rect(X0, TRACE_Y - 4, X1 - X0, 8, tone=Tone(INK, "none"), radius=1)
    c.rect(X0, PLANE_Y - 4, X1 - X0, 10, tone=Tone(MUTE, "none"), radius=1)
    c.text(X0 + 6, TRACE_Y - 16, "pista", TextStyle(anchor="start", size=SMALL_SIZE))
    c.text(X0 + 6, PLANE_Y + 22, "plano de masa", TextStyle(anchor="start", size=SMALL_SIZE))
    # El generador a la izquierda
    c.rect(20, 96, 64, 50, tone=Tone(BLUE_BG, BLUE))
    c.text(52, 121, "driver", TextStyle(size=SMALL_SIZE))
    c.line([(84, 110), (X0, 110), (X0, TRACE_Y)], color=INK)
    c.line([(84, 134), (X0 - 10, 134), (X0 - 10, PLANE_Y)], color=INK)
    # Zona ya cargada: cargas + en la pista y - en el plano
    c.rect(X0 + 2, TRACE_Y + 6, FRONT - X0 - 2, PLANE_Y - TRACE_Y - 12,
           tone=Tone(BLUE_BG, "none"), radius=0)
    for x in range(X0 + 30, FRONT, 40):
        c.text(x, TRACE_Y + 16, "+", CHARGE)
        c.text(x, PLANE_Y - 14, "\N{MINUS SIGN}", CHARGE)
    c.text((X0 + FRONT) / 2, (TRACE_Y + PLANE_Y) / 2, "tensión V entre pista y plano",
           TextStyle(size=SMALL_SIZE, color=BLUE))
    c.line([(FRONT, 60), (FRONT, PLANE_Y + 34)], color=BLUE, dashed=True)
    c.text(FRONT, 48, "frente de onda", TextStyle(size=SMALL_SIZE, color=BLUE))
    c.arrow([(FRONT + 8, 66), (FRONT + 90, 66)], color=BLUE)
    blue_left = TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE)
    c.text(FRONT + 96, 66, "v = c/\u221a\u03b5eff", blue_left)
    c.text((FRONT + X1) / 2, (TRACE_Y + PLANE_Y) / 2 + 18, "aún sin tensión", SMALL)
    # Corriente: hacia la derecha por la pista, de vuelta por el plano, solo hasta el frente
    c.arrow([(220, TRACE_Y - 22), (330, TRACE_Y - 22)], color=INK, width=THIN)
    c.text(275, TRACE_Y - 34, "I = V/Z0", TextStyle(size=SMALL_SIZE))
    c.arrow([(330, PLANE_Y + 30), (220, PLANE_Y + 30)], color=INK, width=THIN)
    c.text(275, PLANE_Y + 44, "retorno, justo debajo", TextStyle(size=SMALL_SIZE))
    c.text(W / 2, H - 12, "la corriente solo circula donde ya ha pasado el frente", SMALL)
    return c.render()
