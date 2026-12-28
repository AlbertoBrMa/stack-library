"""Capítulo 15: falta fase-tierra, con las tres redes de secuencia en serie."""

import itertools

from figures.grid_faults import LEAD, NET_HEIGHT, impedance, sequence_network, wire
from figures.style import BLUE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

X0 = 200.0
GAP = 44.0


def draw() -> str:
    c = Canvas(560, 4 * GAP + 3 * NET_HEIGHT + 6 * LEAD - 30)
    tops = [30 + LEAD + k * (NET_HEIGHT + 2 * LEAD + GAP) for k in range(3)]
    nets = [
        sequence_network(c, X0, tops[0], "red directa", "fuente Vf y Z1", index="1",
                         accent=True),
        sequence_network(c, X0, tops[1], "red inversa", "Z2", index="2"),
        sequence_network(c, X0, tops[2], "red homopolar", "Z0", index="0"),
    ]
    for upper, lower in itertools.pairwise(nets):
        wire(c, [upper.neutral, lower.fault], accent=True)
    back = X0 - 90
    first, last = nets[0].fault, nets[-1].neutral
    wire(c, [last, (last[0], last[1] + 18), (back, last[1] + 18), (back, last[1] - 60)],
         accent=True)
    impedance(c, (back, last[1] - 60), (back, last[1] - 130), "")
    c.text(back - 12, last[1] - 95, "3·Zf", TextStyle(anchor="end", size=SMALL_SIZE))
    wire(c, [(back, last[1] - 130), (back, first[1] - 16), (first[0], first[1] - 16), first],
         accent=True)
    c.text(X0 + 175, tops[1] + NET_HEIGHT / 2, "I0 = I1 = I2", TextStyle(anchor="start",
                                                                       color=BLUE))
    c.text(X0 + 175, tops[1] + NET_HEIGHT / 2 + 20, "= Vf/(Z1 + Z2 + Z0 + 3·Zf)",
           TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))
    return c.render()
