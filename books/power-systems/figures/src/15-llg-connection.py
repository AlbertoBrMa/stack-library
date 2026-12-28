"""Capítulo 15: falta fase-fase-tierra, con las tres redes en paralelo."""

from figures.grid_faults import NET_WIDTH, sequence_network, wire
from figures.style import BLUE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

TOP = 62.0
STEP = NET_WIDTH + 40


def draw() -> str:
    c = Canvas(3 * STEP + 10, 172)
    nets = [
        sequence_network(c, 20, TOP, "red directa", "fuente Vf y Z1", index="1", accent=True),
        sequence_network(c, 20 + STEP, TOP, "red inversa", "Z2", index="2"),
        sequence_network(c, 20 + 2 * STEP, TOP, "red homopolar", "Z0", index="0"),
    ]
    up, down = nets[0].fault[1] - 18, nets[0].neutral[1] + 18
    wire(c, [nets[0].fault, (nets[0].fault[0], up), (nets[2].fault[0], up), nets[2].fault],
         accent=True)
    wire(c, [nets[1].fault, (nets[1].fault[0], up)], accent=True)
    wire(c, [nets[0].neutral, (nets[0].neutral[0], down), (nets[2].neutral[0], down),
             nets[2].neutral], accent=True)
    wire(c, [nets[1].neutral, (nets[1].neutral[0], down)], accent=True)
    c.text(nets[1].fault[0], up - 12, "V0 = V1 = V2; I1 se reparte entre Z2 y Z0",
           TextStyle(size=SMALL_SIZE, color=BLUE))
    return c.render()
