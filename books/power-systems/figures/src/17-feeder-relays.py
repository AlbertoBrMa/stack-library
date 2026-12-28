"""Capítulo 17: el alimentador de referencia con sus tres relés de sobreintensidad."""

from figures import grid_oneline as g
from figures.grid_protection import relay
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

X = 220.0
B0_Y = 200.0
B1_Y = 290.0
STEP = 55.0
LAST = 6          # B6, el final del alimentador
RECLOSER = 3      # R2 está en B3
IK_MAX = ("9,65", "5,75", "3,99", "3,03", "2,44", "2,04", "1,75")
LEFT = TextStyle(size=SMALL_SIZE, anchor="end")
NOTE = TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE)


def draw() -> str:
    c = Canvas(560, 640)
    g.grid(c, X, 70, "red de 132 kV, Scc 2000 a 3000 MVA")
    c.line([(X, 70), (X, 85)])
    bottom = g.transformer(c, X, 85, "132/20 kV, 40 MVA, Dyn11, Xn 25,4 Ω")
    c.line([(X, bottom[1]), (X, 140)])
    g.breaker(c, X, 140)
    c.line([(X, 150), (X, B0_Y)])
    relay(c, X, 175, "R0 51 51N", side=-1)
    g.bus(c, X - 50, X + 50, B0_Y)
    c.text(X - 58, B0_Y, "B0", LEFT)
    c.line([(X, B0_Y), (X, 215)])
    g.breaker(c, X, 215)
    c.line([(X, 225), (X, B1_Y)])
    relay(c, X, 255, "R1 50 51 51N", side=-1, accent=True)
    for k in range(1, 7):
        y = B1_Y + (k - 1) * STEP
        g.bus(c, X - 40, X + 40, y)
        c.text(X - 48, y, f"B{k}", LEFT)
        g.load(c, X + 25, y)
        if k < LAST:
            nxt = y + STEP
            if k == RECLOSER:
                g.breaker(c, X, y + 8)
                c.line([(X, y), (X, y + 8)])
                c.line([(X, y + 18), (X, nxt)])
                relay(c, X, y + 34, "R2 51 51N 79", side=-1)
            else:
                c.line([(X, y), (X, nxt)])
    for k, ik in enumerate(IK_MAX):
        y = B0_Y if k == 0 else B1_Y + (k - 1) * STEP
        c.text(X + 80, y, f"Ik'' máx. {ik} kA", NOTE)
    c.text(X + 80, B1_Y + 5 * STEP + 40, "tramos de 2 km; 0,4 MW en cada nudo", NOTE)
    return c.render()
