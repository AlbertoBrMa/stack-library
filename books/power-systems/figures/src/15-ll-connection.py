"""Capítulo 15: falta fase-fase, con la directa y la inversa en paralelo."""

from figures.grid_faults import NET_HEIGHT, NET_WIDTH, sequence_network, wire
from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

TOP = 62.0
STEP = NET_WIDTH + 40


def draw() -> str:
    c = Canvas(3 * STEP + 10, 190)
    d = sequence_network(c, 20, TOP, "red directa", "fuente Vf y Z1", index="1", accent=True)
    i = sequence_network(c, 20 + STEP, TOP, "red inversa", "Z2", index="2")
    sequence_network(c, 20 + 2 * STEP, TOP, "red homopolar", "Z0", index="0")
    up, down = d.fault[1] - 18, d.neutral[1] + 18
    wire(c, [d.fault, (d.fault[0], up), (i.fault[0], up), i.fault], accent=True)
    wire(c, [d.neutral, (d.neutral[0], down), (i.neutral[0], down), i.neutral], accent=True)
    c.text((d.fault[0] + i.fault[0]) / 2, up - 12, "I1 = \N{MINUS SIGN}I2 = Vf/(Z1 + Z2)",
           TextStyle(size=SMALL_SIZE, color=BLUE))
    c.text(20 + 2 * STEP + NET_WIDTH / 2, TOP + NET_HEIGHT + 50, "sin conectar: I0 = 0",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
