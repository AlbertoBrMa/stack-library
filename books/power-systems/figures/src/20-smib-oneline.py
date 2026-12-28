"""Capítulo 20: la máquina contra el nudo infinito, con la falta en mitad de la línea L2."""

from figures import grid_oneline as g
from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

X_L1, X_L2 = 120.0, 300.0
Y_B, Y_A = 100.0, 300.0
NOTE = TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE)


def _line(c: Canvas, x: float, label: str) -> None:
    top = g.breaker(c, x, Y_B + 14)
    bottom_breaker = Y_A - 14 - g.BREAKER_SIDE
    c.line([(x, Y_B), (x, Y_B + 14)])
    g.feeder(c, top, (x, bottom_breaker))
    c.text(x + g.LABEL_GAP, Y_B + 50, label, g.LABEL)
    end = g.breaker(c, x, bottom_breaker)
    c.line([end, (x, Y_A)])


def draw() -> str:
    c = Canvas(520, 470)
    g.grid(c, 210, Y_B - 26, "nudo infinito: 1,0 p.u., 0°")
    c.line([(210, Y_B - 26), (210, Y_B)])
    g.bus(c, 70, 350, Y_B, "B")
    _line(c, X_L1, "L1: 0,50 p.u.")
    _line(c, X_L2, "L2: 0,50 p.u.")
    g.fault_mark(c, X_L2, (Y_B + Y_A) / 2, "falta trifásica a mitad de L2", color=BLUE)
    g.bus(c, 70, 350, Y_A, "A")
    c.line([(210, Y_A), (210, Y_A + 20)])
    low = g.transformer(c, 210, Y_A + 20, "T: 0,15 p.u.")
    c.line([low, (low[0], low[1] + 20)])
    g.generator(c, 210, low[1] + 20, "G: X'd = 0,30 p.u., H = 4 s")
    c.text(70, 455, "E' constante detrás de X'd (modelo clásico); P = 0,8 p.u.", NOTE)
    return c.render()
