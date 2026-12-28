"""Capítulo 24: las seis funciones del simulador de estabilidad y lo que pasa entre ellas."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTED, WARM

W, H = 170, 64
ROW0, ROW1, ROW2 = 10.0, 110.0, 230.0
X = (20.0, 220.0, 420.0)
SIDE = X[2] + W + 22


def draw() -> str:
    d = BlockDiagram(640, 310)
    flow = d.box(X[2], ROW0, W, 56, "flujo de cargas", ["pandapower o el capítulo 12"],
                 tone=MUTED)
    read = d.box(X[0], ROW1, W, H, "leer", ["texto → diccionario", "de la red (p.u.)"])
    ybus = d.box(X[1], ROW1, W, H, "admitancias",
                 ["Ybus de 9 \N{MULTIPLICATION SIGN} 9", "con líneas fuera"])
    gens = d.box(X[2], ROW1, W, H, "maquinas", ["E' y Pm de cada", "generador"], tone=ACCENT)
    red = d.box(X[2], ROW2, W, H, "reducir",
                ["3 matrices de 3 \N{MULTIPLICATION SIGN} 3:", "antes, durante, después"],
                tone=ACCENT)
    sim = d.box(X[1], ROW2, W, H, "simular", ["RK4 con el paso", "partido en el despeje"],
                tone=WARM)
    cct = d.box(X[0], ROW2, W, H, "tiempo_critico", ["bisección sobre", "«¿estable?»"], tone=WARM)
    d.arrow(read.right(), ybus.left())
    d.arrow(ybus.right(), gens.left())
    d.arrow(gens.bottom(), red.top())
    d.arrow(red.left(), sim.right())
    d.arrow(sim.left(), cct.right())
    d.arrow(flow.bottom(), gens.top())
    d.arrow(flow.right(), (SIDE, flow.right()[1]), (SIDE, red.right()[1]), red.right())
    d.label(SIDE - 6, (ROW1 + ROW2 + H) / 2, "V", anchor="end")
    return d.svg()
